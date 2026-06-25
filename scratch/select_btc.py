import MetaTrader5 as mt5
mt5.initialize()
if mt5.symbol_select("BTCUSD", True):
    print("Successfully selected BTCUSD")
    info = mt5.symbol_info("BTCUSD")
    print(f"Info: {info}")
else:
    print("Failed to select BTCUSD")
    # Try common alternatives
    for alt in ["BTCUSDm", "BTCUSD.m", "BTCUSD_", "BTCUSD!", "BITCOIN", "BTC"]:
        if mt5.symbol_select(alt, True):
            print(f"Found alternative: {alt}")
            break
mt5.shutdown()
