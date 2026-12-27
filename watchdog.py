"""External private endpoint checks for public CI: never print targets or responses."""
import json, os
from monitor import request
def main():
    raw=os.getenv("MONITOR_ENDPOINTS_JSON","")
    if not raw:
        print("External monitoring not configured.")
        return 0
    try:
        endpoints=json.loads(raw)
        if not isinstance(endpoints,list) or not endpoints or len(endpoints)>50:raise ValueError()
        failed=0
        for url in endpoints:
            try:
                status,_=request(url)
                if status!=200:failed+=1
            except Exception:failed+=1
        print("External health check failed." if failed else "External health check passed.")
        return bool(failed)
    except Exception:
        print("External monitor configuration invalid.")
        return 1
if __name__=="__main__":raise SystemExit(main())
