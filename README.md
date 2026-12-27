# Biznes Monitor

A self-hosted, mobile-friendly private dashboard with read-only checks and Telegram outage/recovery notifications. Generic source can be public. Never publish actual configuration, SQLite data or .env files.

## Run privately
Python 3.11+ required, no third-party libraries.
1. Copy config.example.json to config.json and add authorized projects, HTTPS health endpoints, Instagram professional account IDs and Meta ad account IDs. Leave identifiers empty until credentials exist.
2. Set DASHBOARD_PASSWORD to a random password at least 16 characters. Set optional META_ACCESS_TOKEN (read-only permissions), META_API_VERSION, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID in the server's secret environment.
3. Run python3 monitor.py. Default binds 127.0.0.1:8080. Access via local SSH tunnel or an HTTPS reverse proxy with authentication; never expose raw HTTP Basic auth to the internet.
4. For 24/7 use run as a non-root service with persistent private data/ on an existing server. Use a TLS reverse proxy. Back up data securely.
5. Import aggregate CSV daily sales reports from authorized accounts (Uzum, Instagram, Telegram); format project,channel,date,orders,revenue_uzs. The day/channel totals are replaced, not added, to prevent duplication.

## Current capabilities
HTTPS site/API checks every 15 minutes by default; response time; outage and recovery Telegram messages to one explicitly configured owner chat; Instagram follower and media counts; Meta Ads daily spend, impressions and clicks; daily CSV totals. No marketing sends, campaign edits or purchases. Missing metrics are not zero. No private customer records. Instagram/Meta features require authorized Graph API credentials. Uzum and Telegram order API synchronization require separate merchant/bot read access and are not included in this version. Telegram alerts require a bot token and private chat ID; they do not read messages. Failed alert deliveries are saved in a private SQLite outbox and retried on subsequent checks in transition order. The dashboard shows pending alerts; configured does not mean delivery is verified. An ambiguous network failure may cause a duplicate retry. Run only one monitor process per database and test actual outage/recovery delivery in the private chat before relying on notifications. Keep independent external monitoring for failure of the host itself. Optional daily Reels target checks actual published count after a configured cutoff; it does not read scheduled items individually. Optional project telegram_token_env names a secret environment variable for that bot’s read-only getMe API health check (not full end-to-end functionality).

## Tests
python3 -m unittest -v
Public GitHub standard-runner CI tests are generic and have no business credentials. The long-running app and private reports belong on a private server; never publish status snapshots to the public repository or public GitHub Pages.

## Public repository watchdog
The hourly GitHub Actions watchdog is an independent availability check. Set the repository secret MONITOR_ENDPOINTS_JSON to a JSON array of your authorized HTTPS health URLs. It never logs the URLs or response data, but the workflow's overall pass/fail is publicly visible. Scheduled actions may be delayed or suspended; use the private long-running service for reliable alerts. With no secret, it explicitly reports that monitoring is not configured. No actual endpoints are checked from CI until configured.
