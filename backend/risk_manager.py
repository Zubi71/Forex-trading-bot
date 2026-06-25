from models import SignalStatus

class RiskManager:
    def __init__(self, daily_loss_limit_pct=0.20, equity_stop_loss_pct=0.25, target_profit_pct=0.30, rr_ratio=1.5, max_daily_trades=100):
        self.daily_loss_limit_pct = daily_loss_limit_pct
        self.equity_stop_loss_pct = equity_stop_loss_pct
        self.target_profit_pct = target_profit_pct
        self.rr_ratio = rr_ratio
        self.max_daily_trades = max_daily_trades
        self.daily_starting_balance = 0.0
        self.target_profit_reached = False
        self.trades_today = 0

    def set_daily_balance(self, balance: float):
        self.daily_starting_balance = balance
        self.target_profit_reached = False
        self.trades_today = 0

    def is_trading_allowed(self, current_balance: float, current_equity: float) -> bool:
        if self.daily_starting_balance <= 0.0:
            if current_balance <= 0.0:
                print("Current balance is zero or invalid. Trading disabled until balance is restored.")
                return False
            self.daily_starting_balance = current_balance
        
        # 0. Max Daily Trades
        if self.trades_today >= self.max_daily_trades:
            print(f"Max daily trades ({self.max_daily_trades}) reached. Trading stopped.")
            return False

        # 1. Daily Loss Limit
        if self.daily_starting_balance <= 0.0:
            print("Daily starting balance is invalid. Trading disabled.")
            return False
        loss_pct = (self.daily_starting_balance - current_balance) / self.daily_starting_balance
        if loss_pct >= self.daily_loss_limit_pct:
            print(f"Daily loss limit reached ({loss_pct*100:.2f}%). Trading stopped.")
            return False
            
        # 2. Equity Stop Loss (Drawdown)
        drawdown_pct = (current_balance - current_equity) / current_balance
        if drawdown_pct >= self.equity_stop_loss_pct:
            print(f"Equity stop loss reached ({drawdown_pct*100:.2f}% drawdown). Closing all and stopping.")
            return False

        # 3. Target Profit
        profit_pct = (current_balance - self.daily_starting_balance) / self.daily_starting_balance
        if profit_pct >= self.target_profit_pct:
            if not self.target_profit_reached:
                print(f"Target profit reached ({profit_pct*100:.2f}%). Mission accomplished!")
                self.target_profit_reached = True
            return False

        return True

    def calculate_lot_size(self, balance: float, performance_mode="safe"):
        """
        Adaptive lot sizing: 0.01 lot per $100 for safe, 0.01 per $50 for aggressive.
        """
        base_factor = 100 if performance_mode == "safe" else 25
        lot = max(0.01, round((balance / base_factor) * 0.01, 2))
        return lot

    def calculate_position(self, balance: float, current_price: float, signal: SignalStatus, symbol: str, 
                           performance_mode="safe", last_lot=0.0):
        """
        Dynamic Lot Management with multiplier 1.2-1.4.
        Adjusts TP/SL based on symbol volatility.
        """
        # Multiplier logic (Avoid exponential growth, keep it controlled)
        multiplier = 1.2 if performance_mode == "safe" else 1.4
        
        if last_lot > 0:
            lot_size = round(last_lot * multiplier, 2)
        else:
            lot_size = self.calculate_lot_size(balance, performance_mode)
        
        # Max lot cap for safety
        max_lot = 0.5 if performance_mode == "safe" else 2.0
        lot_size = min(lot_size, max_lot)

        # Symbol specific distances
        # XAUUSD: 1.0 point is a significant move.
        # BTCUSD: 50.0 points is a minor move.
        SYMBOL_CONFIGS = {
            "XAUUSD": {"tp": 1.2, "aggressive_tp": 0.5},
            "BTCUSD": {"tp": 150.0, "aggressive_tp": 80.0},
            "ETHUSD": {"tp": 10.0, "aggressive_tp": 5.0},
            "default": {"tp": 1.0, "aggressive_tp": 0.5}
        }
        
        config = SYMBOL_CONFIGS.get(symbol, SYMBOL_CONFIGS["default"])
        tp_dist = config["tp"] if performance_mode == "safe" else config["aggressive_tp"]
        
        sl_dist = tp_dist * self.rr_ratio
            
        sl = 0.0
        tp = 0.0
        
        if signal == SignalStatus.BUY:
            sl = current_price - sl_dist
            tp = current_price + tp_dist
        elif signal == SignalStatus.SELL:
            sl = current_price + sl_dist
            tp = current_price - tp_dist
            
        return lot_size, sl, tp

