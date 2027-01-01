# Security and privacy

Business Monitor is designed for private self-hosting, not for public unauthenticated access. It does not provide a security audit or a guarantee of availability.

- Use a unique strong dashboard password and HTTPS or a private tunnel; default HTTP is for localhost only.
- Use the least-privileged read-only Meta credentials and a dedicated Telegram bot used only for authorized alerts.
- Treat configuration files, database files, tokens and sales reports as private. Never commit them or upload them to issues.
- Only configure HTTPS destinations that you own or are authorized to monitor. Limit access to the host and use a non-root process.
- Back up SQLite data privately. Review the code and network access before production deployment.
- To report a sensitive vulnerability, use GitHub private vulnerability reporting if enabled. Otherwise contact the repository maintainer privately; do not post secrets or exploitable details in a public issue.

The local demo uses synthetic data and no integrations. It does not establish that production integrations or hosting are secure.
