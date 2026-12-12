# Changelog

All notable changes to the leak-detection project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] - 2026-12-13

First stable, integrated release: ML pipeline + hardened Flask API + React dashboard.

### Added
- **ML pipeline**: SVM (RBF) and Random Forest classifiers over 7 features
  (4 vibration-sensor numerics + 3 one-hot `pump_state`); models saved as
  joblib with format validation on load.
- **Synthetic data generator** (`data/generate_data.py`) with CLI
  (`--n-samples`, `--seed`, `--validate`) and post-generation sanity checks.
- **Flask API** (`dashboard/app.py`): session auth, CSRF protection,
  Flask-Limiter (5 login/min per IP), account lockout (5 fails -> 5 min),
  security headers on every response, structlog JSON logging,
  thread-safe sensor state (`ThreadSafeSensorState` with RLock).
- **pipewatch React frontend**: welcome -> demo OTP -> dashboard flow,
  EN/TA/HI i18n, per-node history charts, retry/timeout fetch wrappers.
- **Integration**: `/api/sensors` pipewatch packet feed (auth-exempt for the
  frontend), Vite dev proxy `/api` -> `:5000`.
- **Security test suite**: 22 pytest tests (auth bypass, CSRF, rate limit,
  lockout, headers, XSS) under `tests/security/`.

### Fixed
- sklearn version mismatch (models retrained in runtime env, 1.10.0).
- Feature-count mismatch: scaler now always receives 7 features after
  OneHotEncoder replaced ordinal LabelEncoder.
- Data-quality defects: double noise on leak samples, spectral-entropy
  clipping (26% -> 0), envelope zeros (37% -> 0), pump-state confounding of
  `peak_frequency` (corr 0.52 -> ~0; leak separation Cohen's d ~0.7 -> 6.55).
- `/api/sensors` 302-redirecting instead of returning JSON for the
  unauthenticated frontend poll (endpoint now auth-exempt).

### Security
- bcrypt (12 rounds) replaced SHA-256 password hashing.
- `SECRET_KEY` now required from environment (no fallback); `USERS_CONFIG` /
  `USERS_CONFIG_PATH` for out-of-code credentials.
- Secure cookie flags (HttpOnly, SameSite=Lax, opt-in Secure).
- Removed path leakage from model-load error messages.

### Known Limitations
- 100% test accuracy reflects the synthetic class separation, not
  real-world performance.
- In-memory rate-limit/lockout storage: single-process only.
- Sensor feed is simulated; no real hardware ingestion yet.
