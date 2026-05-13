# Distressed Property Search - Project Documentation

## Overview

Distressed Property Search, branded in the UI as LandWatch, is a monorepo web application for searching tax-delinquent, bank-foreclosed, and state-surplus style property opportunities across New York, New Jersey, and Pennsylvania.

The backend exposes a small FastAPI API, coordinates source scrapers, and stores results in process memory only. The frontend presents a dark, data-dense dashboard with explicit filters, source health, table and map views, source links, pagination, and lazy owner/tax enrichment.

## Architecture Decisions

### Why no database (in-memory only)

The app intentionally avoids a database, ORM, and migrations. Scraped listings are volatile, source availability varies, and the requested workflow is operator-driven: users click `SEARCH` or `FETCH LATEST` when they want fresh results. A single `CacheStore` instance is attached to the FastAPI app and keeps data only for the server process lifetime.

### Why these data sources

- NYC Open Data supplies structured New York tax lien data through a public JSON API.
- CivicSource supplies New Jersey tax lien auction listings.
- Pennsylvania county Tax Claim Bureau pages cover tax claim sale activity for Monroe, Pike, and Wayne counties.
- ZeusAuction is intentionally not used because it does not cover New Jersey.

Together they cover the requested states and distress categories without requiring a paid listing database.

### Scraping approach and rate-limit protection

All source fetches use `httpx` async requests and BeautifulSoup parsing where HTML is required. The backend sends a realistic desktop browser `User-Agent` and waits `REQUEST_DELAY_MIN` to `REQUEST_DELAY_MAX` seconds before every HTTP request inside a scraper.

If a source returns `403`, `429`, times out, or raises an HTTP error, that source is skipped, logged, and represented in `sources_status` as `warning` or `error`. Other sources continue.

### Lazy enrichment via Regrid

Regrid is only called from `GET /api/property/{id}/enrich`, and only for cached NJ/PA properties with a parcel ID. Enrichment fields are cached by `parcel_id` inside the same in-memory store, which protects the free tier and avoids repeat calls during the same server process.

### Cache strategy (key design, TTL, invalidation)

The cache key is a stable SHA-256 hash of normalized `state`, `distress_type`, and `county`. Bid filters are applied after retrieval so the same source scrape can serve multiple price ranges.

Entries expire after `CACHE_TTL_HOURS`. `SEARCH` uses cached data when present and unexpired, otherwise it scrapes. `FETCH LATEST` always scrapes and overwrites the matching key.

## Data Sources

### NYC Open Data

- URL: active endpoint selected at startup from the configured NYC Tax Lien Sale Lists candidates
- Method: JSON REST API through `httpx`
- Fields: BBL/parcel ID, address, borough/county, ZIP code, lien amount or owner name where present
- Source links: NYC Property Information Portal as primary `source_url`, ZoLa as `source_url_zola`, and ACRIS document search as `source_url_acris`
- Limitations: Current implementation reads a broad result set and normalizes likely field aliases because Socrata field names can differ from display labels. Current Tax Lien Sale Lists rows may expose borough, block, lot, house number, and street name rather than a prebuilt BBL/address.

### CivicSource NJ

- URL: `https://www.civicsource.com/search?state=NJ&status=active`
- Method: HTML fetch plus BeautifulSoup listing-card parsing
- Fields: parcel ID, address, county, opening bid, auction date
- Source link: listing card href
- Limitations: HTML class names may change; blocked or JS-rendered responses are surfaced as source warnings.

### Pennsylvania County Tax Claim Bureaus

- Monroe: `https://www.monroecountypa.gov/departments/tax-claim`
- Pike: `https://www.pikepa.org/government/tax_claim/index.php`
- Wayne: `https://taxservices.waynecountypa.gov/`
- Method: HTML fetch plus table/list parsing. Wayne follows the dedicated Tax Services portal sale-list pages, including `/SaleLists/RepositorySaleList`.
- Fields: parcel ID or tax map, address when present, owner name when present, opening bid/upset price/sale price, sale date when present
- Source link: row link or county Tax Claim page
- Limitations: County pages often publish PDFs or linked sale lists; richer extraction can be added per county as formats stabilize.

### Regrid

- URL: `https://app.regrid.com/api/v1/parcel`
- Method: lazy JSON request per property
- Fields: owner name, assessed value, zoning
- Limitations: requires `REGRID_API_KEY`; free tier limits are handled by returning the existing property unchanged and logging a warning.

## API Reference

### `GET /api/properties`

Query params:

- `state`: optional `NY`, `NJ`, `PA`
- `distress_type`: optional `tax_lien`, `foreclosure`, `state_surplus`
- `county`: optional county name
- `min_bid`: optional number
- `max_bid`: optional number
- `page`: default `1`
- `page_size`: default `25`, max `100`

Response:

```json
{
  "total": 0,
  "page": 1,
  "page_size": 25,
  "cached_at": "2026-05-13T14:00:00",
  "sources_status": [
    { "name": "nyc_open_data", "status": "success", "count": 12, "error": null }
  ],
  "results": []
}
```

### `POST /api/fetch`

Body:

```json
{ "state": "NJ", "distress_type": "foreclosure", "county": "Ocean" }
```

Response:

```json
{
  "fetched": 0,
  "sources": [
    { "name": "civicsource", "status": "success", "count": 0, "error": null }
  ]
}
```

### `GET /api/property/{id}/enrich`

Calls Regrid lazily for a cached property and returns the updated `Property` object. NY properties are returned unchanged because NYC Open Data may already include owner fields.

### `GET /api/health`

Response:

```json
{
  "status": "ok",
  "cache_keys": 1,
  "total_properties_in_memory": 25
}
```

## Frontend Structure

- `App.tsx`: dashboard shell, header, cache label, tabs, source status bar
- `FilterPanel.tsx`: state/type/county/bid filters plus explicit `SEARCH` and `FETCH LATEST`
- `PropertyTable.tsx`: dense desktop table, mobile cards, pagination, source and enrichment actions
- `PropertyCard.tsx`: full property summary with source link and owner enrichment
- `PropertyMap.tsx`: Leaflet map with colored distress-type pins and popup summaries
- `StatusBadge.tsx`: distress badges and source health chips
- `useProperties.ts`: client state, explicit search/fetch/enrich actions
- `api/client.ts`: typed API calls

Filter changes do not trigger network requests. Search runs only when the user clicks `SEARCH`, and map geocoding runs only for the current page of results displayed in map mode.

## Map Strategy

Leaflet uses OpenStreetMap tiles and custom CSS `divIcon` pins. Pin colors match distress type:

- tax lien: red
- foreclosure: orange
- state surplus: blue

If a property lacks `lat`/`lng`, `PropertyMap` geocodes by address through Nominatim and caches the result in a browser-memory `Map` keyed by address string.

## Known Limitations & Future Improvements

- CivicSource and county pages can change markup or block plain HTTP requests; Playwright-specific implementations can be added per source.
- Some Pennsylvania county sale lists are often PDFs or linked files, which need source-specific parsers.
- There is no persistence. Restarting the backend clears property, enrichment, and geocode caches.
- State-surplus sources are modeled in the UI/API but no dedicated surplus source is implemented yet.
- Nominatim geocoding runs in the browser and is intentionally sequential to be gentle with rate limits.
- Regrid response normalization is defensive and may need adjustment to match the exact subscribed API payload.

## Known Issues & Fixes

### CivicSource SSL Certificate Verification Failure

Issue: CivicSource requests can fail with an SSL certificate verification error on some Windows/Python environments.

Resolution: `CivicSourceScraper` disables SSL verification for this source by setting `verify_ssl = False`, which is passed to `httpx.AsyncClient` as `verify=False`. The scraper also suppresses the repeated unverified-request warning so the backend logs stay readable.

### ZeusAuction Removed

Issue: ZeusAuction was originally included as a New Jersey foreclosure source, but it does not cover New Jersey. Its active coverage is CO, FL, IN, IA, LA, and MI.

Resolution: `backend/scrapers/nj_zeusauction.py` was removed, `ScrapeService` no longer imports or runs it, and the frontend source labels no longer include ZeusAuction. API `sources_status` responses now only include active configured scrapers.

### Pennsylvania County URL Corrections

Issue: Monroe, Pike, and Wayne county Tax Claim URLs had moved or changed shape.

Resolution: The PA county scraper now uses the current county URLs:

- Monroe: `https://www.monroecountypa.gov/departments/tax-claim`
- Pike: `https://www.pikepa.org/government/tax_claim/index.php`
- Wayne: `https://taxservices.waynecountypa.gov/`

Wayne now follows the dedicated Tax Services portal sale-list pages and parses the property grid from the repository sale list. The PA parser also checks both HTML tables and list items for parcel signals. When parsing finds no parcel data, it logs the page title and first 200 characters of the response body for debugging.

### NYC Open Data Dataset 404

Issue: The previous NYC Open Data dataset ID `s4sh-z6gg` returns `404`.

Resolution: `NYCOpenDataScraper` now checks replacement NYC Tax Lien dataset candidates in order:

- `https://data.cityofnewyork.us/resource/9ryd-98m4.json`
- `https://data.cityofnewyork.us/resource/fuxi-3sqm.json`

The first endpoint returning `200` becomes the active URL. The FastAPI startup process runs this check and logs the active NYC Tax Lien Open Data endpoint. If all candidates fail, the source is marked as a warning and skipped gracefully.

Live verification on May 13, 2026 found both requested replacement candidates returning `404`, while NYC Open Data's Tax Lien Sale Lists dataset is available at:

- `https://data.cityofnewyork.us/resource/9rz4-mjek.json`

That endpoint is included as the third fallback while preserving the requested first-two check order.

### NYC BBL Source URL Parsing

Issue: NYC ACRIS links were previously generated as `BBL={bbl}`, but ACRIS expects borough, block, and lot as separate parameters.

Resolution: The NYC scraper now parses each 10-digit BBL into borough, block, and lot. The primary `source_url` now points to NYC Property Information Portal, `source_url_zola` points to ZoLa, and `source_url_acris` points to the correctly parameterized ACRIS document search URL.

## Setup & Run Instructions

1. Copy environment examples:

   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```

2. Optionally set `REGRID_API_KEY` in `backend/.env`.

3. Start both services on Windows:

   ```powershell
   .\start.bat
   ```

   Or start both services from Git Bash, WSL, macOS, or Linux:

   ```bash
   ./start.sh
   ```

4. Open:

   - Frontend: `http://localhost:5173`
   - Backend docs: `http://localhost:8000/docs`
   - Health check: `http://localhost:8000/api/health`

## Operational Runbook

The operational runbook lives in [RUNBOOK.md](./RUNBOOK.md). It covers startup and shutdown, daily usage, cache behavior, scraper triage, Regrid handling, verification commands, and common production support checks.
