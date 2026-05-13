# Distressed Property Search - Runbook

## Purpose

This runbook is the operating guide for LandWatch, the Distressed Property Search app. Use it to start and stop the local stack, refresh data, verify health, troubleshoot source failures, and understand what data is or is not retained.

## Services

- Backend: FastAPI on `http://localhost:8000`
- Frontend: Vite React app on `http://localhost:5173`
- Backend API docs: `http://localhost:8000/docs`
- Health endpoint: `http://localhost:8000/api/health`

## Local Environment

Required:

- Python 3.11 or newer. Python 3.11 is the target runtime.
- Node.js 20 or newer.
- npm.

Environment files:

- `backend/.env`
- `frontend/.env`

Create them from the examples:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

PowerShell:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

Backend variables:

```env
REGRID_API_KEY=your_key_here
CACHE_TTL_HOURS=4
REQUEST_DELAY_MIN=2.0
REQUEST_DELAY_MAX=3.0
LOG_LEVEL=INFO
```

Frontend variables:

```env
VITE_API_BASE_URL=http://localhost:8000/api
```

## Start The App

### One-command startup

Windows:

```powershell
.\start.bat
```

This opens separate terminal windows for the FastAPI backend and Vite frontend.

Use this from Git Bash, WSL, macOS, or Linux:

```bash
./start.sh
```

### Manual backend startup

Windows Git Bash:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Do not activate with a quoted Windows path such as `"e:\path\.venv\Scripts\activate"`. In Git Bash, activation must be sourced so it can modify the current shell.

macOS, Linux, or WSL:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements.txt
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

### Manual frontend startup

```bash
npm --prefix frontend install
npm --prefix frontend run dev
```

Open `http://localhost:5173`.

## Stop The App

If the services are running in terminals, press `Ctrl+C` in each terminal.

PowerShell process cleanup:

```powershell
Get-CimInstance Win32_Process |
  Where-Object { $_.CommandLine -match 'uvicorn backend.main:app|vite --host' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

## Daily Operator Workflow

1. Start backend and frontend.
2. Open `http://localhost:5173`.
3. Set state, distress type, county, and optional bid range.
4. Click `SEARCH`.
5. If cached data exists for that filter key, results return immediately.
6. If no cache entry exists, the backend runs matching scrapers and stores results in memory.
7. Click `FETCH LATEST` when you explicitly want to bypass cache and overwrite the current filter key.
8. Use table view for scanning and map view for location review.
9. Click `View Original Listing` to inspect the source record.
10. Click `Enrich with Owner Data` on NJ or PA records only when owner, assessed value, or zoning data is needed.

## Cache Rules

- Data is stored only in the FastAPI process memory.
- Restarting the backend clears all property results and enrichment records.
- Cache key is a hash of normalized `state`, `distress_type`, and `county`.
- `min_bid` and `max_bid` are in-memory filters and do not create separate scrape keys.
- Default TTL is 4 hours.
- `SEARCH` uses cache when available and fresh.
- `FETCH LATEST` always scrapes and overwrites cache for the active key.

## Source Failure Handling

Scraper failures are not fatal. One source can fail while other sources continue.

Common source statuses:

- `success`: source ran and returned zero or more records.
- `warning`: source was blocked, rate limited, timed out, or partially failed.
- `error`: scraper raised an unexpected exception.
- `skipped`: source does not apply to the requested state or distress type.

The frontend source status bar surfaces these states. Backend logs include source-specific warnings.

## Regrid Enrichment

Regrid is lazy and per-property:

- Endpoint: `GET /api/property/{id}/enrich`
- Applies to NJ and PA properties with `parcel_id`.
- NY records are returned unchanged.
- Missing `REGRID_API_KEY` returns the original property and logs a warning.
- Regrid `403` or `429` returns the original property and logs a warning.
- Successful enrichment is cached by `parcel_id` in memory.

## Map And Geocoding

- Leaflet renders the map with OpenStreetMap tiles.
- Properties with `lat` and `lng` use those coordinates directly.
- Missing coordinates are geocoded in the browser through Nominatim.
- Browser geocode results are cached by address string for the current page session.
- Geocoding is sequential to avoid aggressive request bursts.

## Smoke Tests

Backend import and syntax check:

```bash
.\.venv\Scripts\python -m compileall backend
```

Windows Git Bash:

```bash
.venv/Scripts/python -m compileall backend
```

macOS, Linux, or WSL:

```bash
.venv/bin/python -m compileall backend
```

Frontend production build:

```bash
npm --prefix frontend run build
```

Health check:

```bash
curl http://localhost:8000/api/health
```

Expected shape:

```json
{
  "status": "ok",
  "cache_keys": 0,
  "total_properties_in_memory": 0
}
```

Seeded API smoke test:

```powershell
@'
from datetime import UTC, datetime
from fastapi.testclient import TestClient
from backend.main import app
from backend.models import Property, SourceStatus

store = app.state.cache_store
key = store.make_key("NJ", "tax_lien", "Ocean")
store.set(
    key,
    [
        Property(
            parcel_id="OC-100",
            address="100 Bay Ave",
            county="Ocean",
            state="NJ",
            distress_type="tax_lien",
            source="civicsource",
            opening_bid=125000,
            source_url="https://example.com/listing",
            fetched_at=datetime.now(UTC),
        )
    ],
    [SourceStatus(name="civicsource", status="success", count=1)],
)

client = TestClient(app)
print(client.get("/api/properties?state=NJ&distress_type=tax_lien&county=Ocean").json()["total"])
print(client.get("/api/health").json())
'@ | .\.venv\Scripts\python -
```

## Troubleshooting

### `python -m venv .venv` cannot copy `venvlauncher.exe`

This usually means `.venv` already exists and a running backend process is locking `.venv/Scripts/python.exe`.

If `.venv` already exists, use it instead of recreating it:

```bash
source .venv/Scripts/activate
python -m pip install -r backend/requirements.txt
```

To rebuild the virtual environment, stop the dev servers first:

```powershell
Get-CimInstance Win32_Process |
  Where-Object { $_.CommandLine -match 'uvicorn backend.main:app|vite' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

Then remove and recreate it from Git Bash:

```bash
rm -rf .venv
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r backend/requirements.txt
```

### Backend port is already in use

Find the process:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object OwningProcess
```

Stop the process if it is an old dev server:

```powershell
Stop-Process -Id <PID> -Force
```

### Frontend port is already in use

Run Vite on another port:

```bash
npm --prefix frontend run dev -- --port 5174
```

If the backend port changes, update `frontend/.env`:

```env
VITE_API_BASE_URL=http://localhost:8000/api
```

### `SEARCH` is slow

This usually means cache miss. The backend is scraping and intentionally sleeping 2 to 3 seconds between HTTP requests. Use `FETCH LATEST` only when fresh data is required.

### Source shows warning

Check whether the source returned `403`, `429`, timeout, or unexpected HTML. A warning is non-fatal. Other sources should still return results.

### Regrid does not fill owner data

Check:

- `REGRID_API_KEY` is set in `backend/.env`.
- The property is NJ or PA.
- The property has `parcel_id`.
- The Regrid daily limit has not been hit.

### Empty results

Try:

- Broader county filter.
- No bid range.
- Correct state and distress type combination.
- `FETCH LATEST` if the cache may have been filled from an earlier empty scrape.

## Verification Completed In This Workspace

The following checks were run during implementation:

- Backend compile check: `python -m compileall backend`
- Backend app import check: `from backend.main import app`
- Seeded API smoke test for properties, enrichment, and health endpoints
- Frontend production build: `npm run build`
- Local server health probe: `GET /api/health`
- Rendered dashboard smoke test with Playwright screenshot fallback

## Operational Notes

- No database means no backup, restore, migration, or seed process.
- Cached data is temporary by design.
- Source parsers are intentionally defensive and can be hardened as each source format is confirmed.
- Playwright is installed as a backend scraping dependency, but current scrapers use `httpx` and BeautifulSoup first.
