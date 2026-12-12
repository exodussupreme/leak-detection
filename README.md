# Pipeline Leak Detection System

An end-to-end irrigation pipeline leak detection system: a Python ML backend (SVM + Random Forest on synthetic vibration-sensor features), a Flask REST API with hardened authentication, and a farmer-first React dashboard (**pipewatch**) with multi-language support (English / Tamil / Hindi).

> **Note:** All sensor data is synthetic/simulated. This project is a prototype for demonstration and security-testing education — not connected to real hardware.

---

## Architecture

```
┌──────────────────────────────┐         ┌──────────────────────────────────┐
│   pipewatch (React/Vite)     │  /api   │      Flask Backend (:5000)       │
│   http://localhost:3000      │ ──────► │                                  │
│                              │  proxy  │  /login  (bcrypt + CSRF +        │
│  Welcome + OTP demo flow     │         │    rate-limit + lockout)         │
│  Live pipeline status        │         │  /api/sensors  (pipewatch        │
│  Per-node history charts     │         │    packet feed, poll 5s)         │
│  EN / TA / HI languages      │         │  /api/sensor-data (full detail)  │
└──────────────────────────────┘         │  SVM + RF model inference        │
                                         └──────────────┬───────────────────┘
                                                        │ joblib
                                         ┌──────────────▼───────────────────┐
                                         │  ML Models (models/*.joblib)     │
                                         │  7 features: 4 numeric +         │
                                         │  3 one-hot pump_state            │
                                         └──────────────────────────────────┘
```

**Data flow:** Flask generates synthetic sensor readings every 2 s → runs them through both classifiers → `/api/sensors` serves them as pipewatch `SensorPacket`s → React polls every 5 s, keeping an 18-reading in-browser history per node.

**Status mapping** (`combined_prob x 100`): `> 70` → `confirmed_leak` · `> 40` → `possible_leak` · else → `healthy`.

---

## Project Structure

```
leak-detection/
├── backend/                  # ML scripts
│   ├── train_model.py        #   Train SVM + RF (OneHotEncoder, 7 features)
│   ├── predict.py            #   Standalone prediction API
│   └── simulate_sensors.py   #   Terminal sensor-network simulation
├── dashboard/                # Flask app
│   ├── app.py                #   Routes, auth, security, model inference
│   ├── requirements.txt      #   Python deps (pinned for the app)
│   └── templates/            #   login.html, index.html (Jinja)
├── pipewatch/                # React + TypeScript frontend
│   ├── src/App.tsx           #   Welcome -> phone+OTP (demo) -> dashboard
│   ├── src/data/sensorData.ts#   SensorPacket contract + providers
│   ├── src/i18n/             #   EN / TA / HI translations
│   └── vite.config.ts        #   Dev proxy /api -> :5000
├── data/
│   ├── generate_data.py      #   Synthetic dataset generator (CLI, validation)
│   └── synthetic_dataset.csv #   2000 rows
├── models/
│   ├── svm_model.joblib      #   SVM (RBF)
│   ├── rf_model.joblib       #   Random Forest (100 trees)
│   ├── scaler.joblib         #   StandardScaler (7 features)
│   ├── onehot_encoder.joblib #   OneHotEncoder for pump_state
│   └── evaluation_report.json
├── tests/
│   ├── conftest.py           #   Pytest fixtures (unique-IP clients, state reset)
│   └── security/             #   22 tests: auth, CSRF, rate-limit, lockout,
│                             #   headers, XSS
├── docs/                     #   Development history & notes
└── requirements.txt          #   Top-level Python deps
```

---

## Quick Start

### Prerequisites
- Python 3.12+ (`pandas`, `scikit-learn`, `flask`, `bcrypt`, `flask-limiter`, `flask-cors`, `structlog`, `joblib`)
- Node.js 18+ (npm)

### 1. Backend

```powershell
cd E:\leak-detection
python -m pip install -r requirements.txt -r dashboard/requirements.txt

# SECRET_KEY is REQUIRED -- the app refuses to start without it
$env:SECRET_KEY = "generate-a-long-random-hex-string"   # PowerShell
# export SECRET_KEY="..."                                # bash

cd dashboard
python app.py          # -> http://localhost:5000
```

Generate a key once with: `python -c "import secrets; print(secrets.token_hex(32))"`

### 2. Frontend

```bash
cd pipewatch
npm install
npm run dev            # -> http://localhost:3000
```

### 3. Log in

Open **http://localhost:5000/login** (or use the React flow on :3000).

Dev credentials (bcrypt-hashed fallback in `app.py`):

| User | Password |
|------|----------|
| `admin` | `SecureAdmin@2026!` |
| `operator` | `PipelineOp#2026!` |
| `demo` | `demo456` |

> For anything beyond local dev, set `USERS_CONFIG` (JSON: `{"user": "bcrypt-hash"}`) or `USERS_CONFIG_PATH` instead of using the fallback.

---

## Retraining the Models

```bash
# Regenerate the dataset (optional -- ships pre-generated, seed configurable)
cd data
python generate_data.py --n-samples 2000 --seed 42 --validate

# Retrain
cd ../backend
python train_model.py
```

Current metrics (on the regenerated dataset -- see caveat below):

| Model | Accuracy | Precision | Recall | F1 |
|-------|----------|-----------|--------|-----|
| SVM (RBF) | 1.00 | 1.00 | 1.00 | 1.00 |
| Random Forest | 1.00 | 1.00 | 1.00 | 1.00 |

**Warning:** 100% test accuracy on synthetic data means the classes are cleanly separable *by construction* (leak implies +15 Hz peak shift). It validates the pipeline end-to-end but is **not** evidence of real-world performance. Feature importances confirm the intended physics: `peak_frequency` dominates (0.56), with `envelope_variation` (0.19) and `spectral_entropy` (0.14) secondary, and one-hot pump states near zero.

---

## Security Features

| Control | Implementation |
|---------|----------------|
| Password storage | bcrypt, 12 rounds |
| Secret management | `SECRET_KEY` env var -- app **fails fast** if unset |
| CSRF | Per-session token, validated on POST /login, rotated on success |
| Rate limiting | Flask-Limiter: 5 login attempts/min, 50/hr, 200/day per IP |
| Account lockout | 5 failed attempts -> 5-minute lock |
| Session cookies | HttpOnly, SameSite=Lax, `SESSION_COOKIE_SECURE` opt-in via env |
| Security headers | CSP, X-Frame-Options: DENY, nosniff, XSS-Protection, Referrer-Policy |
| XSS | Jinja2 auto-escaping (login form) |
| Secrets in code | User hashes configurable via `USERS_CONFIG` env/file |

Environment variables:

| Variable | Required | Purpose |
|----------|----------|---------|
| `SECRET_KEY` | **Yes** | Flask session signing |
| `FLASK_DEBUG` | No (default false) | Enable debug mode |
| `SESSION_COOKIE_SECURE` | No (default false) | Set `true` behind HTTPS |
| `USERS_CONFIG` | No | JSON of bcrypt-hashed credentials |
| `USERS_CONFIG_PATH` | No | Path to JSON credentials file |

## Running the Tests

```bash
cd dashboard
python -m pytest ../tests -v      # 22 security tests, ~2 s
```

## API Reference

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/login` | GET/POST | -- | Login (rate-limited, CSRF) |
| `/logout` | GET | session | Clear session |
| `/` | GET | session | Flask dashboard UI |
| `/api/sensors` | GET | **exempt** | pipewatch packet feed |
| `/api/sensor-data` | GET | session | Full node data + 50-point history |
| `/api/node/<id>` | GET | session | Single-node detail |
| `/frontend` | GET | session | Frontend entry placeholder |

---

## Development History

See [`docs/`](docs/) for the build log (`FINAL_SUMMARY.md`, `REALISTIC_PERFORMANCE.md`) and `leak-detection-challenges-and-lessons.md` (Desktop copy) for the full retrospective: sklearn version mismatches, the zombie-port incident, data-quality recalibration (Cohen's d 0.7 to 6.55), and security hardening.

## Roadmap

- [ ] Replace global state with Redis/DB for multi-worker deployments
- [ ] Real sensor ingestion (replace synthetic generator)
- [ ] CI pipeline running the pytest suite
- [ ] Docker + nginx deployment
- [ ] Structured audit log persistence
#   M D P _ P R O J _ L E A K _ D E T E C T I O N  
 