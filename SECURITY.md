# Security Policy

## Supported Configuration

This project is a **prototype/educational system with simulated data**.
For any deployment beyond localhost development:

- Set `SECRET_KEY` from a secret manager (never in code).
- Set `USERS_CONFIG` or `USERS_CONFIG_PATH` — do not rely on the in-code fallback hashes.
- Set `SESSION_COOKIE_SECURE=true` behind TLS.
- Keep `FLASK_DEBUG=false` (the Werkzeug debugger enables remote code execution).
- Replace the in-memory rate-limit/lockout storage (Redis) if running multiple workers.
- Restrict CORS `origins` in `dashboard/app.py` from `["*"]` to known origins.

## Reporting a Vulnerability

This is a personal/educational project — no formal disclosure channel.
If you find a vulnerability, open an issue describing the finding without
exploit details, or contact the repository owner directly.

## Security Test Coverage

The suite at `tests/security/` verifies (22 tests):

| Area | What's tested |
|------|---------------|
| CSRF | Missing/garbage token rejected; valid token accepted |
| Auth bypass | Protected routes 302 to /login; `/api/sensors` intentionally exempt |
| Rate limiting | 429 on 6th login attempt within a minute |
| Account lockout | 5 failures lock the account even against the correct password |
| Headers | CSP, X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Referrer-Policy |
| XSS | Jinja2 auto-escaping of user input in login responses |

Run: `cd dashboard && python -m pytest ../tests -v`
