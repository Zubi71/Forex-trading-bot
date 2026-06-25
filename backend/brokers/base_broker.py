from abc import ABC, abstractmethod
import pandas as pd
from typing import Optional
from models import BrokerLoginData

class BaseBroker(ABC):
    def __init__(self):
        self.connected = False
        
    @abstractmethod
    def connect(self, login_data: BrokerLoginData) -> bool:
        pass

    @abstractmethod
    def disconnect(self) -> None:
        pass
        
    @abstractmethod
    def get_balance(self) -> float:
        pass

    @abstractmethod
    def get_equity(self) -> float:
        pass

    @abstractmethod
    def get_historical_data(self, symbol: str, timeframe: str, num_bars: int) -> pd.DataFrame:
        """
        timeframe: '1m', '5m', '15m'
        Returns DataFrame with 'time', 'open', 'high', 'low', 'close', 'tick_volume'
        """
        pass

    @abstractmethod
    def place_market_order(self, symbol: str, action: str, lot_size: float, sl: float, tp: float):
        """
        action: 'BUY' or 'SELL'
        """
        pass
    
    @abstractmethod
    def get_open_positions(self):
        pass

    @abstractmethod
    def close_all_positions(self):
        pass
