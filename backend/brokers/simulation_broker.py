import pandas as pd
import numpy as np
import datetime
import uuid
from typing import Optional
from models import BrokerLoginData, SignalStatus
from .base_broker import BaseBroker

class SimulatedBroker(BaseBroker):
    """
    Simulation mode wrapper for MT4 and Quotex if actual APIs are not used.
    Generates synthetic but realistic XAUUSD ticks and tracks simulated trades.
    """
    def __init__(self):
        super().__init__()
        self.balance = 10000.0
        self.open_trades = []
        self.closed_trades = []
        self.current_price = 2300.00
        
    def connect(self, login_data: BrokerLoginData) -> bool:
        self.connected = True
        return True

    def disconnect(self) -> None:
        self.connected = False

    def get_balance(self) -> float:
        return self.balance

    def get_equity(self) -> float:
        equity = self.balance
        for t in self.open_trades:
            equity += t['profit']
        return equity

    def get_historical_data(self, symbol: str, timeframe: str, num_bars: int) -> pd.DataFrame:
        """ Generate synthetic walk data for testing EMA/MACD/RSI """
        dates = pd.date_range(end=datetime.datetime.now(), periods=num_bars, freq='1min')
        
        # Random walk for XAU/USD around 2300.00
        np.random.seed()
        steps = np.random.normal(loc=0.0, scale=0.5, size=num_bars)
        closes = 2300.00 + np.cumsum(steps)
        
        self.current_price = closes[-1]
        
        df = pd.DataFrame({
            'time': dates,
            'open': closes - np.random.uniform(0, 0.2, num_bars),
            'high': closes + np.random.uniform(0, 0.5, num_bars),
            'low': closes - np.random.uniform(0, 0.5, num_bars),
            'close': closes,
            'tick_volume': np.random.randint(100, 1000, num_bars)
        })
        return df

    def place_market_order(self, symbol: str, action: str, lot_size: float, sl: float, tp: float):
        trade_id = str(uuid.uuid4())[:8]
        self.open_trades.append({
            "id": trade_id,
            "symbol": symbol,
            "action": action,
            "entry_price": self.current_price,
            "lot_size": lot_size,
            "sl": float(sl),
            "tp": float(tp),
            "time": str(datetime.datetime.now()),
            "profit": 0.0
        })
        return {"retcode": 10009, "comment": "Simulated successful"}
    
    def update_simulated_trades(self):
        # Update profits and check SL/TP targets
        for t in self.open_trades[:]:
            move = np.random.normal(0, 0.4)
            if t['action'] == "BUY":
                t['profit'] += move * 10
                # Check SL/TP
                if self.current_price <= t['sl'] or self.current_price >= t['tp']:
                     self.balance += t['profit']
                     self._close_sim_trade(t)
            else:
                t['profit'] -= move * 10
                # Check SL/TP
                if self.current_price >= t['sl'] or self.current_price <= t['tp']:
                     self.balance += t['profit']
                     self._close_sim_trade(t)
                     
    def _close_sim_trade(self, t):
        self.closed_trades.append({
            "id": t['id'],
            "symbol": t['symbol'],
            "action": t['action'],
            "entry_price": t['entry_price'],
            "exit_price": self.current_price,
            "lot_size": t['lot_size'],
            "profit": t['profit'],
            "time_open": t['time'],
            "time_close": str(datetime.datetime.now())
        })
        self.open_trades.remove(t)
                
    def get_open_positions(self):
        self.update_simulated_trades()
        return self.open_trades

    def close_all_positions(self):
        for t in self.open_trades[:]:
            self.balance += t['profit']
            self._close_sim_trade(t)

    def get_closed_positions(self):
        return self.closed_trades
