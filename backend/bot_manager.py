import asyncio
import datetime
from models import BrokerLoginData, BrokerType, SignalStatus, BotStateResponse
from brokers.mt5_broker import MT5Broker
from brokers.simulation_broker import SimulatedBroker
from strategy import Strategy
from risk_manager import RiskManager

import logging
import os

# Setup logging
log_file = os.path.join(os.path.dirname(__file__), "bot_debug.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class BotManager:
    def __init__(self):
        self.broker = None
        self.strategy = Strategy()
        self.risk_manager = RiskManager()
        self.running = False
        self.performance_mode = "aggressive"
        self.current_signal = SignalStatus.NO_TRADE
        self.current_symbol = "XAUUSD"
        self.loop_task = None
        
    async def connect(self, data: BrokerLoginData):
        if data.broker_type == BrokerType.MT5:
            self.broker = MT5Broker()
        else:
            self.broker = SimulatedBroker()
            
        success = self.broker.connect(data)
        if success:
            self.risk_manager.set_daily_balance(self.broker.get_balance())
            return True, "Success"
        
        # Return a friendly error message to the frontend
        error_msg = "Failed to connect to broker. Ensure MT5 is open and credentials are correct."
        if data.broker_type == BrokerType.MT5:
            import MetaTrader5 as mt5
            from brokers.mt5_broker import MT5_ERROR_MESSAGES
            last_err = mt5.last_error()
            if last_err:
                code = last_err[0]
                # Code 0 means "Success" — no error was stored, give a generic message
                if code == 0:
                    error_msg = "MT5 connection failed — verify your account ID, password, server, and that MT5 is running."
                else:
                    error_msg = MT5_ERROR_MESSAGES.get(code, last_err[1])
        
        return False, error_msg

    def disconnect(self):
        self.stop_bot()
        if self.broker:
            self.broker.disconnect()
            self.broker = None

    def start_bot(self, performance_mode="safe"):
        if not self.broker or not self.broker.connected:
            raise Exception("Broker not connected.")
        self.running = True
        self.performance_mode = performance_mode
        # Update strategy and risk manager modes
        from strategy import PerformanceMode
        strat_mode = PerformanceMode.AGGRESSIVE if performance_mode == "aggressive" else PerformanceMode.SAFE
        self.strategy.performance_mode = strat_mode
        
        if not self.loop_task or self.loop_task.done():
            self.loop_task = asyncio.create_task(self._trade_loop())

    def stop_bot(self):
        self.running = False
        if self.loop_task:
            self.loop_task.cancel()

    async def _trade_loop(self):
        # Configuration for different asset classes
        ASSET_CONFIGS = {
            "XAUUSD": {
                "aggressive": {"max_orders": 50, "pip_step": 0.5, "spread_limit": 80},
                "safe": {"max_orders": 25, "pip_step": 2.5, "spread_limit": 40}
            },
            "BTCUSD": {
                "aggressive": {"max_orders": 10, "pip_step": 50.0, "spread_limit": 5000},
                "safe": {"max_orders": 5, "pip_step": 150.0, "spread_limit": 2500}
            }
        }
        
        while self.running:
            try:
                # 1. Determine Symbol based on day (0=Mon, ..., 5=Sat, 6=Sun)
                now = datetime.datetime.now()
                is_weekend = now.weekday() >= 5
                SYMBOL = "BTCUSD" if is_weekend else "XAUUSD"
                self.current_symbol = SYMBOL
                
                logger.info(f"Market Check: Day {now.weekday()} | Trading {SYMBOL}")
                
                # 2. Get Config for current symbol
                symbol_cfg = ASSET_CONFIGS.get(SYMBOL, ASSET_CONFIGS["XAUUSD"])
                current_config = symbol_cfg.get(self.performance_mode, symbol_cfg["safe"])

                balance = self.broker.get_balance()
                equity = self.broker.get_equity()
                
                # Check Risk Limit (Equity & Daily Loss & Max Trades)
                if not self.risk_manager.is_trading_allowed(balance, equity):
                    print("Risk limit reached or Max Trades hit. Stopping bot.")
                    if equity < balance * 0.9: # If in significant drawdown, close all
                        self.broker.close_all_positions()
                    self.stop_bot()
                    break

                if not self.running: break

                # Get Data for current symbol
                df_m1 = self.broker.get_historical_data(SYMBOL, "1m", 250)
                df_m5 = self.broker.get_historical_data(SYMBOL, "5m", 250)
                df_m15 = self.broker.get_historical_data(SYMBOL, "15m", 250)
                
                if df_m1.empty or df_m5.empty or df_m15.empty:
                    logger.info(f"Waiting for synced data for {SYMBOL}... (M1: {len(df_m1)}, M5: {len(df_m5)}, M15: {len(df_m15)})")
                    await asyncio.sleep(5)
                    continue

                # Strategy Analysis
                signal = self.strategy.analyze(df_m1, df_m5, df_m15)
                self.current_signal = signal
                
                logger.info(f"Analysis for {SYMBOL}: Signal={signal.value}")
                
                if not self.running: break

                # Position Management
                open_positions = self.broker.get_open_positions()
                symbol_positions = [p for p in open_positions if p['symbol'] == SYMBOL]
                
                # 1. Spread & News Filter
                symbol_info = self.broker.get_symbol_info(SYMBOL)
                if symbol_info:
                    current_spread = symbol_info['spread']
                    if current_spread > current_config['spread_limit']:
                        logger.warning(f"HIGH SPREAD ({current_spread}) > limit ({current_config['spread_limit']}) - Skipping entry.")
                        await asyncio.sleep(10)
                        continue
                else:
                    logger.error(f"Could not get symbol info for {SYMBOL}")

                # 2. Pip Step Logic
                can_open_new = True
                if symbol_positions:
                    last_pos = symbol_positions[-1]
                    current_price = df_m1['close'].iloc[-1]
                    dist = abs(current_price - last_pos['entry_price'])
                    if dist < current_config['pip_step']:
                        can_open_new = False
                
                # 3. Max Orders Check (Concurrent)
                if len(symbol_positions) >= current_config['max_orders']:
                    can_open_new = False

                # Placing new trades
                if signal != SignalStatus.NO_TRADE and can_open_new:
                    current_price = df_m1['close'].iloc[-1]
                    last_lot = symbol_positions[-1]['lot_size'] if symbol_positions else 0.0
                    
                    lot, sl, tp = self.risk_manager.calculate_position(
                        balance, current_price, signal, SYMBOL, 
                        performance_mode=self.performance_mode,
                        last_lot=last_lot
                    )
                    
                    print(f"ENTRY: {SYMBOL} - {signal.value} (Positions: {len(symbol_positions)+1}/{current_config['max_orders']})")
                    self.broker.place_market_order(SYMBOL, signal.value, lot, sl, tp)
                    self.risk_manager.trades_today += 1
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Trading loop error: {e}", exc_info=True)
            
            if not self.running: break
            await asyncio.sleep(5) # Slow down loop for M1/M5 strategy
        print("Trading loop fully stopped.")

    def get_state(self) -> BotStateResponse:
        is_conn = bool(self.broker and self.broker.connected)
        active_trades = self.broker.get_open_positions() if is_conn else []
        closed_trades = self.broker.get_closed_positions() if hasattr(self.broker, 'get_closed_positions') and is_conn else []
        
        return BotStateResponse(
            broker_connected=is_conn,
            balance=self.broker.get_balance() if is_conn else 0.0,
            equity=self.broker.get_equity() if is_conn else 0.0,
            running=self.running,
            performance_mode=self.performance_mode,
            current_signal=self.current_signal,
            current_symbol=self.current_symbol,
            active_trades=active_trades,
            closed_trades=closed_trades
        )

bot_manager = BotManager()
