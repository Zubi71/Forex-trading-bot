import MetaTrader5 as mt5
if not mt5.initialize():
    print("initialize() failed")
    quit()

symbols = mt5.symbols_get()
print(f"Total symbols: {len(symbols)}")
for s in symbols:
    if "BTC" in s.name or "XAU" in s.name:
        print(f"Symbol: {s.name}, Visible: {s.visible}, Select: {s.select}")

mt5.shutdown()
