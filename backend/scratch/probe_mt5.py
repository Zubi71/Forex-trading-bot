import MetaTrader5 as mt5
import json

def probe_mt5():
    if not mt5.initialize():
        print(json.dumps({"error": "initialize() failed", "code": mt5.last_error()}))
        return

    account_info = mt5.account_info()
    if account_info is None:
        print(json.dumps({"error": "No account info available", "code": mt5.last_error()}))
    else:
        # Convert to dict, excluding things that might not be JSON serializable if any
        info_dict = account_info._asdict()
        print(json.dumps(info_dict, indent=2))
    
    mt5.shutdown()

if __name__ == "__main__":
    probe_mt5()
