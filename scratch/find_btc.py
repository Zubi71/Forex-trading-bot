import MetaTrader5 as mt5
mt5.initialize()
symbols = mt5.symbols_get("*BTCUSD*")
if symbols:
    for s in symbols:
        print(f"Match: {s.name}")
else:
    print("No match for *BTCUSD*")
mt5.shutdown()
