# FINTERM — Personal Finance Dashboard

Bloomberg-style local finance dashboard with AI-powered categorisation.

## Quick Start

```bash
# macOS / Linux
./start.sh

# Windows
start.bat
```

Open **http://localhost:5173** in your browser.

---

## First-time Setup

1. Go to **Accounts** → add your bank accounts (checking, savings, home loan, car loan)
2. Click **Upload PDF** in the top-right corner
3. Select an account, pick the statement month/year, drag in your PDF
4. The app parses transactions, runs Gemini AI categorisation, and saves to SQLite

## AI Categorisation (Gemini)

Set your `GOOGLE_API_KEY` environment variable before starting:

```bash
export GOOGLE_API_KEY="your-key-here"
./start.sh
```

**How the 3-layer system works:**

| Layer | Source | Speed | Notes |
|-------|--------|-------|-------|
| 1 | SQLite merchant cache | Instant | Merchant seen before → reuse result, no API call |
| 2 | Gemini AI | ~0.5s/txn | Smart, contextual, handles novel merchants |
| 3 | Keyword rules | Instant | 50+ regex patterns; offline fallback if Gemini fails |

Once Gemini classifies a merchant, it's stored in `merchant_cache` and never sent to the API again.
You can inspect and clear the cache at **Settings → Merchant Cache** (or via `GET /api/settings/cache/merchants`).

Transactions with confidence < 60% are **flagged** with a ⚠ badge for your review.

## Interactive Categorisation

Click any category cell in the Transactions table to instantly reassign it via dropdown.
The change is saved to SQLite immediately.

## PDF Export

Dashboard → **Export PDF** → downloads a formatted report with summary, charts, and transaction detail.

## Data Persistence

All data lives in `backend/finance_app.db` (SQLite). Nothing is sent to the cloud except Gemini API calls for categorisation.

## Project Structure

```
finance-dashboard/
├── backend/
│   ├── main.py               FastAPI app
│   ├── models.py             SQLAlchemy models
│   ├── services/
│   │   ├── categorizer.py    Gemini + keyword categoriser
│   │   ├── pdf_parser.py     PDF → transactions extractor
│   │   └── report_generator.py  PDF report builder
│   ├── routers/              API endpoints
│   ├── uploads/              Uploaded PDFs (local)
│   └── finance_app.db        SQLite database
├── frontend/
│   └── src/
│       ├── pages/            Dashboard, Transactions, Accounts, Settings
│       └── components/       UI components
├── start.sh                  macOS/Linux launcher
└── start.bat                 Windows launcher
```

## Tech Stack

- **Backend:** Python · FastAPI · SQLAlchemy · SQLite · pdfplumber · ReportLab · google-generativeai
- **Frontend:** React 18 · Vite · TailwindCSS · Recharts
