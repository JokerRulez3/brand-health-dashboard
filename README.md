# Brand Health Dashboard — Smart Asset Analytics (Demo)

A demo-ready full-stack scaffold you can run locally or on Replit/Lovable. It computes a heuristic **Brand Health Score (0–850)** from sample DAM data and renders a simple dashboard (gauge + KPIs + top assets).

## Quickstart (Local)

### Prereqs
- Docker + Docker Compose **or**
- Python 3.11 + Node 20

### Option A: Docker (recommended)
```bash
docker compose up --build
```
Open: http://localhost:5173 (frontend) — API: http://localhost:8000

### Option B: Manual run
Backend:
```bash
python -m venv .venv && source .venv/bin/activate  # on Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Frontend (in another terminal):
```bash
cd frontend
npm install
npm run dev
```

## Endpoints (API)
- `GET /scores/overview` — Overall score + KPIs + top assets
- `POST /scores/recompute` — Recompute with weights body: `{ rights, expiry, usage, color, engagement }` (sums to ~1)

## Sample Data
- `sample/assets.csv`, `sample/usage.csv`, `sample/palettes.json`

## Notes
- Color consistency is **simplified** in this demo (randomized per brand for visual variety). Replace `deltaE_simple` with a true Lab ΔE*00 implementation using thumbnails for production/MVP.
- The weights sliders re-normalize to sum ~1 and trigger `/scores/recompute` live.
