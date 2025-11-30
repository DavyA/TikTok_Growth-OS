# TikTok Growth-OS

Initial scaffold for the TikTok analytics dashboard described in the SRS. The stack pairs a Python/FastAPI backend (TikTok API ingestion, analytics, exports) with a Next.js frontend shell for dashboards.

## Backend (FastAPI)
- `backend/app/main.py` boots the API with routers for auth, videos, exports, and insights.
- `backend/app/services` contains TikTok API client wrappers and analytics helpers for derived metrics + recommendations.
- `backend/app/tasks.py` and `celery_app.py` configure Celery + Redis for background syncs.
- `backend/app/models.py` defines PostgreSQL tables for accounts, videos, and daily stats.

### Run locally
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # update secrets
uvicorn app.main:app --reload
```
Celery worker + beat (in separate shells):
```bash
celery -A celery_app.celery worker -l info
celery -A celery_app.celery beat -l info
```
Run analytics unit tests:
```bash
pytest
```

### Insights API
- `GET /insights/recommendations?account_id=...` returns suggestion strings based on engagement, timing, hooks, and hashtags from the latest synced stats.

## Frontend (Next.js)
A TypeScript dashboard shell lives in `frontend/` and now fetches live data from the backend if `NEXT_PUBLIC_ACCOUNT_ID` is set; otherwise it falls back to mocked data mirroring the SRS metrics.

### Run frontend
```bash
cd frontend
npm install
# configure API URL/account: cp .env.local.example .env.local and set NEXT_PUBLIC_ACCOUNT_ID
npm run dev
```

## Exports
`POST /export/smart` saves CSV/XLSX including derived metrics (ER, Hook Rate, Virality) filtered by viral threshold and date range.
