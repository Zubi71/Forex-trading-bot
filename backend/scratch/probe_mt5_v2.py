import MetaTrader5 as mt5
import os

def probe_mt5():
    if not mt5.initialize():
        print("initialize() failed, error code =", mt5.last_error())
        return

    # Check connection
    terminal_info = mt5.terminal_info()
    if terminal_info:
        print(f"Connected to terminal: {terminal_info.name}")
        print(f"Terminal Trade allowed: {terminal_info.trade_allowed}")
    
    # Check account
    account_info = mt5.account_info()
    if account_info:
        print(f"Account: {account_info.login}, Balance: {account_info.balance}, Equity: {account_info.equity}")
        print(f"Account Trade allowed: {account_info.trade_allowed}")

    # Check symbols for Gold
    symbols = mt5.symbols_get()
    if symbols:
        gold_symbols = [s.name for s in symbols if "XAUUSD" in s.name]
        print(f"Found Gold symbols: {gold_symbols}")

        # Check specific symbol info for XAUUSD (if it exists)
        for sym in gold_symbols:
            info = mt5.symbol_info(sym)
            if info:
                print(f"Symbol: {sym}, Spread: {info.spread}, Trade Mode: {info.trade_mode}")
                print(f"Symbol {sym} visible: {info.visible}, select: {info.select}")
    else:
        print("No symbols found. Is MT5 connected to a broker account?")

    mt5.shutdown()

if __name__ == "__main__":
    probe_mt5()
