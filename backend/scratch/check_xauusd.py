import MetaTrader5 as mt5

def check():
    mt5.initialize()
    symbol = "XAUUSD"
    info = mt5.symbol_info(symbol)
    if info is None:
        print(f"Symbol {symbol} not found. Trying to find gold symbols:")
        symbols = mt5.symbols_get()
        gold_symbols = [s.name for s in symbols if "XAU" in s.name or "GOLD" in s.name.upper()]
        print(gold_symbols)
    else:
        print(f"Symbol {symbol} found!")
        rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M1, 0, 5)
        if rates is None:
            print("Failed to get rates")
        else:
            print(f"Got {len(rates)} rates")
    mt5.shutdown()

if __name__ == "__main__":
    check()
