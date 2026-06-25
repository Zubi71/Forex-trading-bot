import pandas as pd
import numpy as np
from models import SignalStatus
from enum import Enum

class PerformanceMode(Enum):
    AGGRESSIVE = "aggressive"
    SAFE = "safe"

class Strategy:
    def __init__(self, ema_fast=9, ema_slow=21, ema_trend_fast=50, ema_trend_slow=200, 
                 rsi_period=14, performance_mode=PerformanceMode.SAFE):
        self.ema_fast = ema_fast
        self.ema_slow = ema_slow
        self.ema_trend_fast = ema_trend_fast
        self.ema_trend_slow = ema_trend_slow
        self.rsi_period = rsi_period
        self.performance_mode = performance_mode

    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Assumes df has 'close' column.
        """
        if len(df) < self.ema_trend_slow:
            return df

        # EMA for Entry
        df['EMA_Fast'] = df['close'].ewm(span=self.ema_fast, adjust=False).mean()
        df['EMA_Slow'] = df['close'].ewm(span=self.ema_slow, adjust=False).mean()
        
        # EMA for Trend Filtering
        df['EMA_50'] = df['close'].ewm(span=self.ema_trend_fast, adjust=False).mean()
        df['EMA_200'] = df['close'].ewm(span=self.ema_trend_slow, adjust=False).mean()

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=self.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.rsi_period).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        return df

    def analyze(self, df_m1: pd.DataFrame, df_m5: pd.DataFrame, df_m15: pd.DataFrame) -> SignalStatus:
        """
        Optimized Scalping Strategy for Gold:
        1. Trend Alignment: M15 and M5 must agree on direction (EMA 50/200).
        2. Entry Signal: M1 price action relative to EMA 9/21.
        3. Momentum Filter: RSI on M1 to avoid overbought/oversold entries.
        """
        df_m1 = self.calculate_indicators(df_m1)
        df_m5 = self.calculate_indicators(df_m5)
        df_m15 = self.calculate_indicators(df_m15)

        if len(df_m1) < self.ema_trend_slow or len(df_m5) < self.ema_trend_slow or len(df_m15) < self.ema_trend_slow:
            return SignalStatus.NO_TRADE

        # Current values
        curr_m1 = df_m1.iloc[-1]
        curr_m5 = df_m5.iloc[-1]
        curr_m15 = df_m15.iloc[-1]
        
        # 1. Macro Trend (M15)
        m15_uptrend = curr_m15['close'] > curr_m15['EMA_50']
        m15_downtrend = curr_m15['close'] < curr_m15['EMA_50']

        # 2. Intermediate Trend (M5)
        m5_uptrend = curr_m5['close'] > curr_m5['EMA_50']
        m5_downtrend = curr_m5['close'] < curr_m5['EMA_50']

        # 3. Entry Confirmation (M1)
        m1_pullback_buy = curr_m1['close'] > curr_m1['EMA_Fast'] and curr_m1['EMA_Fast'] > curr_m1['EMA_Slow']
        m1_pullback_sell = curr_m1['close'] < curr_m1['EMA_Fast'] and curr_m1['EMA_Fast'] < curr_m1['EMA_Slow']

        # RSI filtering
        rsi_buy_limit = 80 if self.performance_mode == PerformanceMode.AGGRESSIVE else 70
        rsi_sell_limit = 20 if self.performance_mode == PerformanceMode.AGGRESSIVE else 30

        # Trend requirement
        buy_trend = m5_uptrend and (self.performance_mode == PerformanceMode.AGGRESSIVE or m15_uptrend)
        sell_trend = m5_downtrend and (self.performance_mode == PerformanceMode.AGGRESSIVE or m15_downtrend)

        # BUY SIGNAL
        if buy_trend and m1_pullback_buy and curr_m1['RSI'] < rsi_buy_limit:
            return SignalStatus.BUY

        # SELL SIGNAL
        if sell_trend and m1_pullback_sell and curr_m1['RSI'] > rsi_sell_limit:
            return SignalStatus.SELL

        # Safe-mode fallback: allow faster M5-aligned entries if M15 is not yet fully aligned
        if self.performance_mode == PerformanceMode.SAFE:
            if m5_uptrend and curr_m1['close'] > curr_m1['EMA_Fast'] and curr_m1['RSI'] < 85:
                return SignalStatus.BUY
            if m5_downtrend and curr_m1['close'] < curr_m1['EMA_Fast'] and curr_m1['RSI'] > 15:
                return SignalStatus.SELL

        return SignalStatus.NO_TRADE

