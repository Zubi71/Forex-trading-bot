import MetaTrader5 as mt5
mt5.initialize()
if mt5.symbol_select("BTC", True):
    info = mt5.symbol_info("BTC")
    print(f"Name: {info.name}")
    print(f"Trade Mode: {info.trade_mode}")
    print(f"Path: {info.path}")
    print(f"Ask: {info.ask}, Bid: {info.bid}")
    rates = mt5.copy_rates_from_pos("BTC", mt5.TIMEFRAME_M1, 0, 10)
    if rates is not None:
        print(f"Successfully got {len(rates)} rates for BTC")
    else:
        print("Failed to get rates for BTC")
else:
    print("Failed to select BTC")
mt5.shutdown()
