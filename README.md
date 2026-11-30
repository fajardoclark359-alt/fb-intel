# FB-Intel — Facebook-Only OSINT Dashboard

A Meltwater-style social listening dashboard focused exclusively on Facebook. Connect Pages, collect public posts, search with keywords/boolean queries, tag sentiment, and export results. Includes scheduled collection, OAuth, alerts, webhooks, and PDF reports.

[![Backend API](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi)](https://github.com/fajardoclark359-alt/fb-intel/tree/main/backend)
[![Frontend](https://img.shields.io/badge/Frontend-Next.js-000000?logo=nextdotjs)](https://github.com/fajardoclark359-alt/fb-intel/tree/main/frontend)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/Python-3.13%2B-blue?logo=python)](https://www.python.org/)
[![CI / Live API Tests](https://github.com/fajardoclark359-alt/fb-intel/actions/workflows/ci.yml/badge.svg)](https://github.com/fajardoclark359-alt/fb-intel/actions/workflows/ci.yml)

## 🔗 Live Demo / Deployment

There is no hosted live instance yet. To run your own live deployment:

**Option A — Docker (one command, includes Postgres + Redis + Celery):**
```bash
git clone https://github.com/fajardoclark359-alt/fb-intel.git
cd fb-intel
cp backend/.env.example backend/.env
# Edit backend/.env with your FACEBOOK_APP_ID / FACEBOOK_APP_SECRET
docker-compose up --build
```
- Backend API: `http://localhost:8000`
- Frontend: `http://localhost:3000`

**Option B — Deploy to a cloud platform:**
- **Backend:** Render, Railway, Fly.io, or DigitalOcean App Platform (point it at `./backend`, run `uvicorn app.main:app`)
- **Frontend:** Vercel or Netlify (point it at `./frontend`, set `NEXT_PUBLIC_API_URL` to your backend URL)
- **Redis:** Required for Celery scheduled collection (Render/Railway Redis add-on, or self-hosted)

Once deployed, replace the placeholder below with your live URL:

> 🌐 **Live app:** _(deploy your own — see instructions above)_

## Architecture

- **Backend:** FastAPI (Python) + SQLAlchemy + JWT auth + Celery (background tasks)
- **Frontend:** Next.js 14 + Tailwind CSS + Recharts + Lucide icons
- **Data source:** Facebook Graph API (v18.0) via Page access tokens or Facebook OAuth
- **Queue:** Redis + Celery (scheduled/background collection)
- **Database:** SQLite by default (switch to PostgreSQL via `DATABASE_URL` env var)
- **Export:** CSV, XLSX, PDF

## Project Structure

```
fb-intel/
├── backend/           # FastAPI API
│   ├── app/
│   │   ├── main.py           # API routes & app wiring
│   │   ├── models.py         # SQLAlchemy models (Users, Pages, Posts, Alerts, Webhooks)
│   │   ├── schemas.py        # Pydantic request/response models
│   │   ├── crud.py           # Database CRUD
│   │   ├── auth.py           # JWT auth (local login)
│   │   ├── oauth.py          # Facebook OAuth flow
│   │   ├── collector.py      # Facebook Graph API client + sentiment analysis
│   │   ├── search.py         # Search wrapper
│   │   ├── boolean_search.py # Boolean query parser (AND, OR, NOT, quotes)
│   │   ├── export.py         # CSV / XLSX / PDF export
│   │   ├── database.py       # Session management
│   │   ├── celery_app.py     # Celery app config
│   │   ├── alerts.py         # Alert checking + webhook delivery
│   │   └── tasks/
│   │       ├── __init__.py
│   │       └── collection_tasks.py  # Celery background tasks
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/           # Next.js app
│   ├── app/
│   │   ├── page.tsx          # Dashboard
│   │   ├── search/page.tsx   # Search & results
│   │   ├── saved-searches/page.tsx
│   │   ├── pages/page.tsx    # Page connections
│   │   ├── alerts/page.tsx   # Alert monitoring
│   │   ├── webhooks/page.tsx # Webhook endpoints
│   │   ├── oauth-success/page.tsx  # Facebook OAuth callback
│   │   ├── login/page.tsx
│   │   └── register/page.tsx
│   ├── components/
│   │   ├── navbar.tsx
│   │   ├── stats-cards.tsx
│   │   ├── charts.tsx
│   │   ├── posts-table.tsx
│   │   └── search-form.tsx
│   └── lib/api.ts            # API client
├── docker-compose.yml
└── README.md
```

## Quick Start (Local, No Docker)

### Backend

```bash
cd /home/hunterx/fb-intel/backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env to add FACEBOOK_APP_ID and FACEBOOK_APP_SECRET
uvicorn app.main:app --reload --port 8000
```

API docs: `http://localhost:8000/docs`

### Frontend

```bash
cd /home/hunterx/fb-intel/frontend
npm install
npm run dev
```

App: `http://localhost:3000`

### Celery Worker (for scheduled background collection)

```bash
# In the backend directory, with venv activated
celery -A app.celery_app worker --loglevel=info
# And for the scheduler:
celery -A app.celery_app beat --loglevel=info
```

### With Docker (includes Celery worker + beat)

```bash
cd /home/hunterx/fb-intel
docker-compose up --build
```

- Backend API: `http://localhost:8000`
- Frontend: `http://localhost:3000`
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

## 🧪 Running the Live Tests

The backend includes a live integration test suite under `tests/test_api.py` that
exercises every major endpoint (auth, health, pages, token status, dashboard,
search, saved searches, webhooks). It runs on every push via GitHub Actions.

Run locally:

```bash
cd backend
pip install -r requirements.txt
pip install pytest
python -m pytest ../tests/test_api.py -v
```

Expected output: `7 passed`.

Tests are also enforced in CI (`.github/workflows/ci.yml`) on every push and
pull request, so the live API is verified automatically.

---

## Features

| Feature | Description |
|---------|-------------|
| **Page Connection** | Connect Facebook Pages via Page ID + access token, or via Facebook OAuth |
| **Data Collection** | Collect posts via Graph API (manual or scheduled via Celery every 30 min) |
| **Search** | Keyword, date range, Page, sentiment filters |
| **Boolean Search** | AND, OR, NOT, quoted phrases, `-term` exclusion (`/search/explain` to test queries) |
| **Sentiment Analysis** | Auto-tags posts as positive / neutral / negative (TextBlob) |
| **Dashboard** | Stats cards, volume-over-time chart, sentiment pie, top Pages chart |
| **Saved Searches** | Save keyword queries to monitor over time |
| **Alerts** | Check saved searches against recent posts; view triggered alerts |
| **Webhooks** | Register endpoints to receive HTTP POST alerts with HMAC signing |
| **Export** | CSV, XLSX, PDF reports of search results |
| **Auth** | Local email/password OR Facebook OAuth login |

---

## How to Use

### 1. Register / Log In
Create an account at `http://localhost:3000/register`, or log in at `/login`. You can also click **"Connect with Facebook"** to authenticate via Facebook OAuth.

### 2. Connect a Facebook Page
Go to **Connected Pages**. You need:
- **Page ID** (numeric, e.g. `20531316728`)
- **Page Name** (display name)
- **Page Access Token** (from Graph API Explorer or Facebook OAuth)

Or use **Connect with Facebook** on the login page to auto-import your Pages via OAuth.

### 3. Collect Posts
Click **Collect** on a Page, **Collect All** on the dashboard, or let the Celery worker run on a schedule (every 30 minutes).

### 4. Search
Go to **Search**. Enter a keyword or boolean query:
- `product launch` — AND (both terms)
- `launch OR release` — OR
- `launch NOT cancelled` — NOT
- `"exact phrase"` — quoted phrase
- `-spam` — exclude term

Filter by date, Page, and sentiment. Export to CSV or PDF.

### 5. Saved Searches & Alerts
Save a search query under **Saved Searches**. Go to **Alerts** to check for new matching posts, or configure **Webhooks** to receive automatic HTTP POST notifications.

---

## Getting a Facebook Page Access Token

You cannot scrape arbitrary Facebook profiles. You must use the Graph API with a Page access token:

1. Create a Facebook App at https://developers.facebook.com
2. Complete **Business Verification**
3. Add **Facebook Login** and request `pages_read_engagement` permission
4. Generate a Page access token via Graph API Explorer, or use the built-in OAuth flow
5. Paste the Page ID and token into FB-Intel

**Important:** You can only collect from Pages that have authorized your app. Unauthorized scraping violates Facebook's Platform Terms and can result in legal action and IP bans.

---

## API Endpoints

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register user |
| POST | `/auth/token` | Login (JWT) |
| GET | `/auth/me` | Current user |
| GET | `/auth/facebook/login` | Facebook OAuth redirect |
| GET | `/auth/facebook/callback` | Facebook OAuth callback |
| GET | `/auth/facebook/url` | Get Facebook OAuth URL |

### Pages
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/pages` | List connected Pages |
| POST | `/pages` | Connect a Page |
| DELETE | `/pages/{id}` | Remove a Page |

### Collection
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/collect` | Collect posts for one Page (sync) |
| POST | `/collect/all` | Collect from all Pages (sync) |
| POST | `/collect/task/{page_id}` | Collect via Celery (async) |
| POST | `/collect/task/all` | Collect all via Celery (async) |
| GET | `/collect/task/{task_id}` | Check Celery task status |

### Search & Export
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/search` | Search posts (keyword/boolean/filters) |
| GET | `/search/explain?q=...` | Explain a boolean query |
| GET | `/export/csv` | Export results as CSV |
| GET | `/export/pdf` | Export results as PDF |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/dashboard/stats` | Dashboard metrics |
| GET | `/dashboard/volume?days=30` | Post volume time series |

### Alerts & Webhooks
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/alerts` | List triggered alerts |
| POST | `/alerts/check` | Check saved searches for new alerts |
| GET | `/webhooks` | List webhook endpoints |
| POST | `/webhooks` | Add a webhook endpoint |
| DELETE | `/webhooks/{id}` | Remove a webhook endpoint |

### Saved Searches
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/saved-searches` | List saved searches |
| POST | `/saved-searches` | Create saved search |
| DELETE | `/saved-searches/{id}` | Delete saved search |

---

## Compliance

- GDPR / CCPA apply to any personal data you store.
- Honor data deletion requests.
- Do not collect from Pages without authorization.
- Respect Graph API rate limits.
- Webhook payloads include HMAC-SHA256 signatures if a secret is configured.

---

## Next Steps (Production Hardening)

- Add rate-limit handling with exponential backoff for Graph API
- Add long-lived token auto-refresh (60-day tokens)
- Add real-time Facebook webhooks (push instead of poll)
- Add PDF report scheduling and email delivery
- Add multi-team / organization support
- Add PostgreSQL with connection pooling
- Add audit logging for all data access