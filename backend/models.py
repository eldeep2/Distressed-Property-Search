from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field, HttpUrl

DistressType = Literal["tax_lien", "foreclosure", "state_surplus"]
SourceName = Literal["nyc_open_data", "civicsource", "pa_county", "regrid"]
SourceState = Literal["success", "warning", "error", "skipped"]


class Property(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    parcel_id: str | None = None
    address: str
    city: str | None = None
    county: str
    state: Literal["NY", "NJ", "PA"]
    zip_code: str | None = None
    distress_type: DistressType
    source: SourceName
    opening_bid: float | None = None
    assessed_value: float | None = None
    lien_amount: float | None = None
    owner_name: str | None = None
    zoning: str | None = None
    auction_date: date | None = None
    source_url: str
    source_url_zola: str | None = None
    source_url_acris: str | None = None
    lat: float | None = None
    lng: float | None = None
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SourceStatus(BaseModel):
    name: SourceName
    status: SourceState
    count: int = 0
    error: str | None = None


class PropertyResponse(BaseModel):
    total: int
    page: int
    page_size: int
    cached_at: datetime | None
    sources_status: list[SourceStatus]
    results: list[Property]


class FetchRequest(BaseModel):
    state: str | None = None
    distress_type: DistressType | None = None
    county: str | None = None


class FetchResponse(BaseModel):
    fetched: int
    sources: list[SourceStatus]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    cache_keys: int
    total_properties_in_memory: int


class ScrapeResult(BaseModel):
    data: list[Property]
    status: SourceStatus
