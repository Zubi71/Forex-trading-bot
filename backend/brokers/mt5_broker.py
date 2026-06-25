import MetaTrader5 as mt5
import pandas as pd
import os
import time
import datetime
from typing import Optional
from models import BrokerLoginData, SignalStatus
from .base_broker import BaseBroker

# Common MT5 terminal installation paths on Windows
MT5_TERMINAL_PATHS = [
    r"C:\Program Files\MetaTrader 5\terminal64.exe",
    r"C:\Program Files (x86)\MetaTrader 5\terminal64.exe",
    r"C:\Program Files\Exness MT5 Terminal\terminal64.exe",
    r"C:\Program Files\Exness Group\MetaTrader 5\terminal64.exe",
]

MT5_ERROR_MESSAGES = {
    -1:  "Internal error",
    -2:  "Wrong parameter",
    -3:  "Old MetaTrader 5 terminal version — please update MT5",
    -5:  "No IPC connection to terminal — make sure MetaTrader 5 is open and logged in",
    -6:  "Authorization failed — check account ID, password, and server name",
    -7:  "Internal IPC error",
    -8:  "Terminal not found — MetaTrader 5 must be installed and running",
    -10000: "Auto trading disabled — enable it in MT5: Tools → Options → Expert Advisors → Allow Algo Trading",
}

class MT5Broker(BaseBroker):
    def connect(self, login_data: BrokerLoginData) -> bool:
        print(f"DEBUG: Initializing MT5 connection to {login_data.broker_type}...")

        # Find the installed MT5 terminal path
        terminal_path = None
        for path in MT5_TERMINAL_PATHS:
            if os.path.exists(path):
                terminal_path = path
                print(f"DEBUG: Found MT5 terminal at: {path}")
                break

        # Shut down any previous session first to avoid stale auth state
        mt5.shutdown()

        # Pass credentials directly into initialize() — this is the correct way
        # to authenticate when the terminal may have a different/cached account.
        # A plain initialize() with no creds will try the last-used account and
        # fail with -6 if that account no longer authorizes.
        # Strip whitespace and validate account_id is numeric
        account_id_clean = login_data.account_id.strip()
        if not account_id_clean.isdigit():
            print(f"DEBUG: Invalid account ID '{account_id_clean}' — must be numeric")
            return False

        init_kwargs = {
            "login": int(account_id_clean),
            "password": login_data.password,
        }
        if terminal_path:
            init_kwargs["path"] = terminal_path
        if login_data.server:
            init_kwargs["server"] = login_data.server

        print(f"DEBUG: Calling mt5.initialize(login={login_data.account_id}, server={login_data.server})...")
        if not mt5.initialize(**init_kwargs):
            error = mt5.last_error()
            friendly = MT5_ERROR_MESSAGES.get(error[0], error[1])
            print(f"DEBUG: initialize() failed — code {error[0]}: {friendly}")
            mt5.shutdown()
            return False

        # Verify we are actually logged into the right account.
        # MT5 terminal may take a moment to fully authenticate after initialize(),
        # so we retry account_info() up to 5 times before giving up.
        account_info = None
        for attempt in range(5):
            account_info = mt5.account_info()
            if account_info is not None:
                break
            print(f"DEBUG: account_info() returned None, retrying ({attempt+1}/5)...")
            time.sleep(1)

        if account_info is None:
            error = mt5.last_error()
            code = error[0] if error else 0
            # Code 0 means MT5 has no error — terminal is connected but account
            # info is not yet available. Treat as connected anyway.
            if code == 0:
                print("DEBUG: MT5 initialized OK but account_info() still None — treating as connected.")
                self.connected = True
                return True
            friendly = MT5_ERROR_MESSAGES.get(code, error[1] if error else "Unknown error")
            print(f"DEBUG: account_info() returned None — code {code}: {friendly}")
            mt5.shutdown()
            return False

        print(f"DEBUG: Logged in! Account={account_info.login}, Server={account_info.server}, Balance={account_info.balance}")
        self.connected = True
        return True

    def disconnect(self) -> None:
        mt5.shutdown()
        self.connected = False

    def get_balance(self) -> float:
        account_info = mt5.account_info()
        return account_info.balance if account_info else 0.0

    def get_equity(self) -> float:
        account_info = mt5.account_info()
        return account_info.equity if account_info else 0.0

    def get_historical_data(self, symbol: str, timeframe: str, num_bars: int) -> pd.DataFrame:
        tf_map = {
            '1m': mt5.TIMEFRAME_M1,
            '5m': mt5.TIMEFRAME_M5,
            '15m': mt5.TIMEFRAME_M15
        }
        mt5_tf = tf_map.get(timeframe, mt5.TIMEFRAME_M1)
        
        rates = mt5.copy_rates_from_pos(symbol, mt5_tf, 0, num_bars)
        if rates is None or len(rates) == 0:
            return pd.DataFrame()
            
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df

    def _get_filling_mode(self, symbol: str):
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            return mt5.ORDER_FILLING_IOC
        
        filling_mode = symbol_info.filling_mode
        # Use literal bitmask values as some MT5 library versions lack SYMBOL_FILLING_FOK/IOC
        if filling_mode & 1: # SYMBOL_FILLING_FOK
            return mt5.ORDER_FILLING_FOK
        elif filling_mode & 2: # SYMBOL_FILLING_IOC
            return mt5.ORDER_FILLING_IOC
        else:
            return mt5.ORDER_FILLING_RETURN

    def place_market_order(self, symbol: str, action: str, lot_size: float, sl: float, tp: float):
        order_type = mt5.ORDER_TYPE_BUY if action == "BUY" else mt5.ORDER_TYPE_SELL
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            print(f"Could not get tick for {symbol}")
            return None
            
        price = tick.ask if action == "BUY" else tick.bid
        filling = self._get_filling_mode(symbol)
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(lot_size),
            "type": order_type,
            "price": price,
            "sl": float(sl),
            "tp": float(tp),
            "deviation": 20,
            "magic": 234000,
            "comment": "AI Bot Trade",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling,
        }
        result = mt5.order_send(request)
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            print(f"Order failed: {result.retcode} - {result.comment}")
        else:
            print(f"Order placed successfully: {result.order}")
        return result

    def get_open_positions(self):
        positions = mt5.positions_get()
        if positions is None:
            return []
        
        results = []
        for p in positions:
            results.append({
                "id": str(p.ticket),
                "symbol": p.symbol,
                "action": "BUY" if p.type == mt5.ORDER_TYPE_BUY else "SELL",
                "entry_price": p.price_open,
                "lot_size": p.volume,
                "sl": p.sl,
                "tp": p.tp,
                "time": str(pd.to_datetime(p.time, unit='s')),
                "profit": p.profit
            })
        return results

    def get_symbol_info(self, symbol: str):
        info = mt5.symbol_info(symbol)
        if info is None:
            return None
        return {
            "spread": info.spread,
            "ask": info.ask,
            "bid": info.bid,
            "trade_mode": info.trade_mode
        }

    def close_all_positions(self):
        positions = mt5.positions_get()
        if positions is None:
            return
        
        for p in positions:
            tick = mt5.symbol_info_tick(p.symbol)
            order_type = mt5.ORDER_TYPE_SELL if p.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
            price = tick.bid if p.type == mt5.ORDER_TYPE_BUY else tick.ask
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": p.symbol,
                "volume": p.volume,
                "type": order_type,
                "position": p.ticket,
                "price": price,
                "deviation": 20,
                "magic": 234000,
                "comment": "Close All",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            result = mt5.order_send(request)
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                print(f"Failed to close position {p.ticket}: {result.comment}")

    def get_closed_positions(self):
        # Fetch deals from the last 24 hours
        from_date = datetime.datetime.now() - datetime.timedelta(days=1)
        to_date = datetime.datetime.now() + datetime.timedelta(days=1)
        deals = mt5.history_deals_get(from_date, to_date)
        if deals is None:
            return []
            
        results = []
        for d in deals:
            # Only consider closed trades (deal out) with a valid symbol
            if d.entry == mt5.DEAL_ENTRY_OUT and d.symbol:
                results.append({
                    "id": str(d.ticket),
                    "symbol": d.symbol,
                    "action": "SELL" if d.type == mt5.DEAL_TYPE_SELL else "BUY",
                    "entry_price": 0.0, # Deal out only has exit price, but we can return d.price as exit
                    "exit_price": d.price,
                    "lot_size": d.volume,
                    "profit": d.profit,
                    "time_open": "", # History deals don't easily link to open time without history_orders_get
                    "time_close": str(pd.to_datetime(d.time, unit='s'))
                })
        # Sort by time close descending
        results.reverse()
        return results
