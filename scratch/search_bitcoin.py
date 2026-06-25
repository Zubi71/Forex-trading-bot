import MetaTrader5 as mt5
mt5.initialize()
symbols = mt5.symbols_get()
for s in symbols:
    if s.description and ("Bitcoin" in s.description or "BTC" in s.name):
        print(f"Symbol: {s.name}, Description: {s.description}")
mt5.shutdown()
