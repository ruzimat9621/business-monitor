# Business Monitor / Biznes Monitor

A small, self-hosted dashboard for shop owners and independent businesses that manage multiple sales channels. It combines service availability, read-only social/advertising metrics and aggregate daily sales reports without uploading customer data to a central service.

**Status:** early-stage project. The interface is currently in Uzbek. External integrations need your own authorized accounts; the local demo needs no API keys.

## Try it in two minutes

Prerequisite: Python 3.11 or newer with timezone data, no third-party Python packages.

```sh
git clone https://github.com/ruzimat9621/business-monitor.git
cd business-monitor
python3 demo.py
```

Open http://127.0.0.1:8081 and sign in with the username and temporary password printed in the terminal. The demo contains fictional stores, sample sales, social metrics and a simulated outage. It binds only to your computer, never calls external APIs, and deletes its temporary database on normal exit. Stop it with Ctrl+C. The numbers are illustrative, not real customer activity.

## What it does

| Feature | Current support |
| --- | --- |
| Website and API health | HTTPS checks, response latency, optional response substring |
| Telegram | Bot API health and configured private-chat outage/recovery alerts |
| Instagram | Authorized professional-account follower and media counts; daily Reels target |
| Meta Ads | Authorized account-level daily spend, impressions and clicks |
| Daily sales | Aggregate CSV import, replacing the matching date/channel totals |
| Data storage | Local SQLite; mobile-friendly web interface |

It does not send marketing messages, modify advertising campaigns, place orders, ingest customer identities, or automatically synchronize marketplace orders.

## Run with your own private data

1. Copy `config.example.json` to `config.json` and replace the example with your own authorized projects and HTTPS health endpoints.
2. Set a strong unique `DASHBOARD_PASSWORD` (at least 16 characters). Optional secrets: `META_ACCESS_TOKEN`, `META_API_VERSION`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. Keep these in a private environment, never in the repository.
3. Run `python3 monitor.py`. Visit http://127.0.0.1:8080 (username: admin).
4. For 24/7 deployment use a non-root service with a persistent private database, an HTTPS reverse proxy and access controls, or a private SSH tunnel. Do not expose unencrypted Basic authentication or publish the dashboard data.
5. Use the CSV uploader for daily aggregate sales. Example format: `project,channel,date,orders,revenue_uzs`. The project and channel must match the configuration; the date must not be in the future. Re-importing a row replaces the previous total.

Default interval is 15 minutes, minimum configured interval 5 minutes. The default time zone is Asia/Tashkent and revenue is recorded in UZS. The check loop records only sanitized errors, not API responses or tokens. Missing metrics are not treated as zero.

### Reliability notes

- Run only one monitor process per database. Telegram failure notifications are queued in SQLite and retried in order on future checks; ambiguous network failures may produce duplicate notifications. Test the delivery yourself before relying on alerts.
- Telegram bot health checks verify the bot API, not the entire user experience. The Instagram Reels count checks published items, not scheduled drafts; incomplete media listings are not interpreted as zero.
- The optional hourly GitHub Actions watchdog requires a private `MONITOR_ENDPOINTS_JSON` repository secret containing authorized HTTPS endpoints. Its pass/fail status may be public; URLs and response bodies are not printed. Scheduled GitHub runs can be delayed or suspended. Use independent monitoring for host availability.
- See [SECURITY.md](SECURITY.md) before deploying.

## Tests and contributions

```sh
python3 -m unittest -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to reproduce an issue, suggest an integration, and contribute code without exposing business data.

## O‘zbekcha

Business Monitor bir nechta savdo kanalini yuritadigan tadbirkorlar uchun shaxsiy nazorat paneli. Sayt, Telegram bot va ruxsat berilgan Instagram/Meta ko‘rsatkichlarini tekshiradi, savdo bo‘yicha kunlik CSV hisobotlarini saqlaydi. Muammo va tiklanish haqida sozlangan Telegram chatiga xabar beradi.

Sinov uchun `python3 demo.py` buyrug‘ini bajaring, terminaldagi login/parol bilan http://127.0.0.1:8081 sahifasini oching. Namuna ma’lumotlari haqiqiy xaridorlarga tegishli emas. Ishchi konfiguratsiya, tokenlar va ma’lumotlar bazasini GitHub’ga yuklamang.
