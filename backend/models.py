from pydantic import BaseModel
from typing import Optional, List
from enum import Enum

class SignalStatus(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    NO_TRADE = "NO TRADE"

class BrokerType(str, Enum):
    MT5 = "MT5"
    MT4 = "MT4"
    QUOTEX = "QUOTEX"

class TradeRequest(BaseModel):
    symbol: str
    action: SignalStatus
    lot_size: float
    sl: float
    tp: float

class BrokerLoginData(BaseModel):
    broker_type: BrokerType
    account_id: str
    password: str
    server: Optional[str] = None

class TradeRecord(BaseModel):
    id: str
    symbol: str
    action: SignalStatus
    entry_price: float
    lot_size: float
    sl: float
    tp: float
    time: str
    profit: float = 0.0

class ClosedTradeRecord(BaseModel):
    id: str
    symbol: str
    action: str
    entry_price: float
    exit_price: float
    lot_size: float
    profit: float
    time_open: str
    time_close: str


class PerformanceMode(str, Enum):
    AGGRESSIVE = "aggressive"
    SAFE = "safe"

class BotStateResponse(BaseModel):
    broker_connected: bool
    balance: float
    equity: float
    running: bool
    performance_mode: PerformanceMode
    current_signal: SignalStatus
    current_symbol: str = "XAUUSD"
    active_trades: List[TradeRecord]
    closed_trades: List[ClosedTradeRecord] = []
