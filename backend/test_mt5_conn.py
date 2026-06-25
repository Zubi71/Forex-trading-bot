import MetaTrader5 as mt5
import sys

def test_conn():
    if not mt5.initialize():
        print(f"FAILED: initialize() failed, error code: {mt5.last_error()}")
        return
    
    terminal_info = mt5.terminal_info()
    if terminal_info:
        print(f"SUCCESS: Terminal info: {terminal_info.name}, build: {terminal_info.build}")
        print(f"Algo Trading enabled: {terminal_info.trade_allowed}")
    else:
        print("FAILED: Could not get terminal info")
    
    mt5.shutdown()

if __name__ == "__main__":
    test_conn()
