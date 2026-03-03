# Email Spam Detection Agent — Deployment Guide

## Quick Start (Docker Compose — recommended)

```bash
# 1. Clone / navigate to the project
cd spam_agent/

# 2. Build and start all 3 containers
docker compose up --build -d

# 3. Watch logs
docker compose logs -f

# 4. Open the dashboard
open http://localhost:8000
```

## Services

| Container | URL | Purpose |
|---|---|---|
| `spam_agent_api` | http://localhost:8000 | FastAPI agent + web UI |
| `spam_agent_api` | http://localhost:8000/docs | Swagger API docs |
| `spam_classifier` | http://localhost:8001/health | ML inference service |
| `spam_postgres` | localhost:5432 | PostgreSQL (audit + feedback) |

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Interactive dashboard |
| `POST` | `/triage` | Classify raw email text |
| `POST` | `/ui/triage_file` | Upload `.eml`, `.pdf`, `.json`, `.txt`, `.msg` |
| `POST` | `/webhook` | Push email from mail server (Postfix/Exchange) |
| `POST` | `/feedback` | Submit analyst correction |
| `POST` | `/explain` | Get explanation for an email |
| `GET` | `/report` | Weekly metrics summary |

## Configuration (`.env`)

Edit `.env` before running. Key variables:

```env
# Database — switches to PostgreSQL when using Docker Compose
DATABASE_URL=postgresql://spam_user:spam_pass@postgres:5432/spam_db

# IMAP (only if connecting to a real mailbox)
IMAP_HOST=imap.yourdomain.com
IMAP_USER=security@yourdomain.com
IMAP_PASSWORD=changeme

# SMTP alerts (only if you want analyst email notifications)
SMTP_HOST=smtp.yourdomain.com
ALERT_RECIPIENT=security-team@yourdomain.com
```

## Classification Thresholds

| Probability | Action | Feature Flag |
|---|---|---|
| `p >= 0.80` | QUARANTINE | `high_confidence_spam` |
| `0.20 < p < 0.80` | UNCERTAIN | `uncertain_band` |
| `p <= 0.20` | DELIVER | `high_confidence_ham` |

## Local Development (no Docker)

```bash
# Install deps
python -m pip install -r requirements.txt

# Run the agent (hot-reload)
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Run the classifier separately (optional — agent uses local fallback if unavailable)
cd classifier_api
python -m uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

## Stopping / Cleaning Up

```bash
# Stop containers
docker compose down

# Stop + remove volumes (wipes database)
docker compose down -v
```

## Scaling Up (when ready)

- **> 10k emails/day**: increase `--workers` in the Dockerfile CMD
- **High availability**: migrate to Kubernetes (`kubectl apply -f k8s/`)
- **Connect real mailbox**: fill `IMAP_*` vars in `.env`, run `python -m app.ingest.imap_listener`
