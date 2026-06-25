import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
import MetaTrader5 as mt5
from strategy import Strategy, PerformanceMode

def main():
    if not mt5.initialize():
        print("Failed to initialize MT5")
        return
        
    symbol = "XAUUSD"
    
    def get_data(tf_str, mt5_tf, num_bars=250):
        rates = mt5.copy_rates_from_pos(symbol, mt5_tf, 0, num_bars)
        if rates is None or len(rates) == 0:
            return pd.DataFrame()
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df

    df_m1 = get_data("1m", mt5.TIMEFRAME_M1)
    df_m5 = get_data("5m", mt5.TIMEFRAME_M5)
    df_m15 = get_data("15m", mt5.TIMEFRAME_M15)
    
    if df_m1.empty or df_m5.empty or df_m15.empty:
        print("Data is empty")
        return

    print("Data fetched:")
    print("M1:", len(df_m1))
    print("M5:", len(df_m5))
    print("M15:", len(df_m15))

    strategy = Strategy(performance_mode=PerformanceMode.AGGRESSIVE)
    signal = strategy.analyze(df_m1, df_m5, df_m15)
    print("Aggressive Signal:", signal)

    strategy_safe = Strategy(performance_mode=PerformanceMode.SAFE)
    signal_safe = strategy_safe.analyze(df_m1, df_m5, df_m15)
    print("Safe Signal:", signal_safe)

    # Calculate and print current indicators
    df_m1 = strategy.calculate_indicators(df_m1)
    df_m5 = strategy.calculate_indicators(df_m5)
    df_m15 = strategy.calculate_indicators(df_m15)
    
    curr_m1 = df_m1.iloc[-1]
    curr_m5 = df_m5.iloc[-1]
    curr_m15 = df_m15.iloc[-1]
    
    print("\n--- Current State ---")
    print(f"M15 Close: {curr_m15['close']:.2f} | EMA50: {curr_m15.get('EMA_50'):.2f}")
    print(f"M5 Close: {curr_m5['close']:.2f} | EMA50: {curr_m5.get('EMA_50'):.2f}")
    print(f"M1 Close: {curr_m1['close']:.2f} | EMA9: {curr_m1.get('EMA_Fast'):.2f} | EMA21: {curr_m1.get('EMA_Slow'):.2f} | RSI: {curr_m1.get('RSI'):.2f}")
    
    # Conditions
    m15_uptrend = curr_m15['close'] > curr_m15['EMA_50']
    m5_uptrend = curr_m5['close'] > curr_m5['EMA_50']
    m1_buy = curr_m1['close'] > curr_m1['EMA_Fast'] and curr_m1['EMA_Fast'] > curr_m1['EMA_Slow']
    
    m15_downtrend = curr_m15['close'] < curr_m15['EMA_50']
    m5_downtrend = curr_m5['close'] < curr_m5['EMA_50']
    m1_sell = curr_m1['close'] < curr_m1['EMA_Fast'] and curr_m1['EMA_Fast'] < curr_m1['EMA_Slow']
    
    print("\n--- Buy Conditions ---")
    print(f"M15 Uptrend: {m15_uptrend}")
    print(f"M5 Uptrend: {m5_uptrend}")
    print(f"M1 Buy Setup: {m1_buy}")
    print(f"RSI < 70 (Aggr): {curr_m1.get('RSI') < 70}")
    
    print("\n--- Sell Conditions ---")
    print(f"M15 Downtrend: {m15_downtrend}")
    print(f"M5 Downtrend: {m5_downtrend}")
    print(f"M1 Sell Setup: {m1_sell}")
    print(f"RSI > 30 (Aggr): {curr_m1.get('RSI') > 30}")

    mt5.shutdown()

if __name__ == "__main__":
    main()
