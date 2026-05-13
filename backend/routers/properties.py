from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..models import HealthResponse, Property, PropertyResponse, SourceStatus
from ..scrapers.regrid import RegridService
from ..services.scrape_service import ScrapeService
from ..store import CacheStore

router = APIRouter()


def get_store(request: Request) -> CacheStore:
    return request.app.state.cache_store


def get_scrape_service(request: Request) -> ScrapeService:
    return request.app.state.scrape_service


@router.get("/properties", response_model=PropertyResponse)
async def get_properties(
    state: str | None = Query(default=None),
    distress_type: str | None = Query(default=None),
    county: str | None = Query(default=None),
    min_bid: float | None = Query(default=None),
    max_bid: float | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    store: CacheStore = Depends(get_store),
    scrape_service: ScrapeService = Depends(get_scrape_service),
) -> PropertyResponse:
    key = store.make_key(state, distress_type, county)
    entry = store.get_entry(key)
    if entry is None:
        data, statuses = await scrape_service.fetch(state, distress_type, county, overwrite_cache=True)
        entry = store.get_entry(key)
        cached_at = entry.created_at if entry else None
        sources_status = statuses
    else:
        data = entry.data
        cached_at = entry.created_at
        sources_status = entry.sources_status

    filtered = _filter_bid_range(data, min_bid, max_bid)
    start = (page - 1) * page_size
    end = start + page_size
    return PropertyResponse(
        total=len(filtered),
        page=page,
        page_size=page_size,
        cached_at=cached_at,
        sources_status=sources_status,
        results=filtered[start:end],
    )


@router.get("/property/{property_id}/enrich", response_model=Property)
async def enrich_property(
    property_id: str,
    store: CacheStore = Depends(get_store),
) -> Property:
    found = store.find_property(property_id)
    if not found:
        raise HTTPException(status_code=404, detail="Property not found in memory cache")

    property_data, key, index = found
    regrid = RegridService(store)
    enriched = await regrid.enrich(property_data)
    store.update_property(key, index, enriched)
    return enriched


@router.get("/health", response_model=HealthResponse)
async def health(store: CacheStore = Depends(get_store)) -> HealthResponse:
    stats = store.stats()
    return HealthResponse(
        status="ok",
        cache_keys=stats["keys"],
        total_properties_in_memory=stats["total_properties"],
    )


def _filter_bid_range(
    data: list[Property],
    min_bid: float | None,
    max_bid: float | None,
) -> list[Property]:
    def price(prop: Property) -> float | None:
        return prop.opening_bid if prop.opening_bid is not None else prop.lien_amount

    results: list[Property] = []
    for prop in data:
        amount = price(prop)
        if min_bid is not None and (amount is None or amount < min_bid):
            continue
        if max_bid is not None and (amount is None or amount > max_bid):
            continue
        results.append(prop)
    return results
