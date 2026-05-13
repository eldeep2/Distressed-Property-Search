from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from ..models import FetchRequest, FetchResponse
from ..routers.properties import get_scrape_service
from ..services.scrape_service import ScrapeService

router = APIRouter()


@router.post("/fetch", response_model=FetchResponse)
async def fetch_latest(
    payload: FetchRequest,
    scrape_service: ScrapeService = Depends(get_scrape_service),
) -> FetchResponse:
    properties, statuses = await scrape_service.fetch(
        payload.state,
        payload.distress_type,
        payload.county,
        overwrite_cache=True,
    )
    return FetchResponse(fetched=len(properties), sources=statuses)
