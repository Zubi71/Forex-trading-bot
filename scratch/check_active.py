import MetaTrader5 as mt5
import time
mt5.initialize()
symbols = mt5.symbols_get()
count = 0
for s in symbols:
    if s.select:
        tick = mt5.symbol_info_tick(s.name)
        if tick and (time.time() - tick.time) < 300: # Active in last 5 mins
            print(f"Active Symbol: {s.name}, Price: {tick.ask}")
            count += 1
    if count > 10: break
if count == 0:
    print("No active symbols found (Market likely closed)")
mt5.shutdown()
