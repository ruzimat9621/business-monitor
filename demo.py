"""Local-only demonstration with synthetic data and no external API calls."""
import json
import os
import secrets
import tempfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import monitor


def main():
    # Never inherit a production credential in the demo process.
    for key in ("META_ACCESS_TOKEN", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        os.environ.pop(key, None)
    os.environ["DASHBOARD_PASSWORD"] = secrets.token_urlsafe(18)
    with tempfile.TemporaryDirectory(prefix="business-monitor-demo-") as directory:
        root = Path(directory)
        monitor.DB = root / "demo.sqlite"
        monitor.CONFIG = root / "config.json"
        projects = [
            {"name": "Demo clothing store", "sales_channels": ["Instagram", "Marketplace"]},
            {"name": "Demo service business", "sales_channels": ["Telegram"]},
        ]
        monitor.CONFIG.write_text(json.dumps({"projects": projects}), encoding="utf-8")
        day = monitor.dt.datetime.now(monitor.TZ).date().isoformat()
        monitor.record(projects[0]["name"], "Example website", "ok", "Demo: HTTP 200 · 120 ms", notify=False)
        monitor.record(projects[1]["name"], "Example API", "error", "Demo: simulated outage", notify=False)
        monitor.import_sales(
            "project,channel,date,orders,revenue_uzs\n"
            f"Demo clothing store,Instagram,{day},5,750000\n"
            f"Demo clothing store,Marketplace,{day},3,420000\n"
            f"Demo service business,Telegram,{day},2,150000\n"
        )
        monitor.metric(projects[0]["name"], "Instagram", day, "followers_count", 1250)
        monitor.metric(projects[0]["name"], "Meta Ads", day, "spend", 5, "USD")
        # No check loop; the example config has no network destinations.
        with ThreadingHTTPServer(("127.0.0.1", 8081), monitor.Handler) as server:
            print("Synthetic demo only: http://127.0.0.1:8081", flush=True)
            print("Username: admin", flush=True)
            print("Password:", os.environ["DASHBOARD_PASSWORD"], flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
