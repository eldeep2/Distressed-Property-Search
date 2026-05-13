from __future__ import annotations

import logging

import httpx

from ..config import USER_AGENT, get_settings
from ..models import Property
from ..store import CacheStore

logger = logging.getLogger(__name__)


class RegridService:
    endpoint = "https://app.regrid.com/api/v1/parcel"

    def __init__(self, store: CacheStore) -> None:
        self.store = store
        self.settings = get_settings()

    async def enrich(self, property_data: Property) -> Property:
        if property_data.state == "NY":
            return property_data
        if not property_data.parcel_id:
            return property_data
        cached = self.store.get_enrichment(property_data.parcel_id)
        if cached:
            return self._apply(property_data, cached)
        if not self.settings.regrid_api_key:
            logger.warning("REGRID_API_KEY is missing; returning property without enrichment")
            return property_data

        params = {
            "token": self.settings.regrid_api_key,
            "parcel_id": property_data.parcel_id,
            "address": property_data.address,
        }
        try:
            async with httpx.AsyncClient(
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                timeout=self.settings.request_timeout_seconds,
            ) as client:
                response = await client.get(self.endpoint, params=params)
                if response.status_code in {403, 429}:
                    logger.warning("Regrid limit or permission issue: %s", response.status_code)
                    return property_data
                response.raise_for_status()
                payload = response.json()
        except (httpx.TimeoutException, httpx.HTTPError) as exc:
            logger.warning("Regrid enrichment failed for %s: %s", property_data.id, exc)
            return property_data

        enrichment = self._normalize(payload)
        self.store.set_enrichment(property_data.parcel_id, enrichment)
        return self._apply(property_data, enrichment)

    @staticmethod
    def _normalize(payload: dict) -> dict:
        candidate = payload.get("parcel") or payload.get("result") or payload
        fields = candidate.get("fields") if isinstance(candidate.get("fields"), dict) else candidate
        owner_name = (
            fields.get("owner_name")
            or fields.get("owner")
            or fields.get("mailadd")
            or fields.get("ll_owner")
        )
        assessed = (
            fields.get("assessed_value")
            or fields.get("assess_val")
            or fields.get("total_assessed_value")
            or fields.get("market_value")
        )
        zoning = fields.get("zoning") or fields.get("zoning_code") or fields.get("zoning_description")
        return {
            "owner_name": owner_name,
            "assessed_value": RegridService._float_or_none(assessed),
            "zoning": zoning,
        }

    @staticmethod
    def _float_or_none(value) -> float | None:
        if value is None:
            return None
        try:
            return float(str(value).replace("$", "").replace(",", ""))
        except ValueError:
            return None

    @staticmethod
    def _apply(property_data: Property, enrichment: dict) -> Property:
        return property_data.model_copy(
            update={
                "owner_name": enrichment.get("owner_name") or property_data.owner_name,
                "assessed_value": enrichment.get("assessed_value") or property_data.assessed_value,
                "zoning": enrichment.get("zoning") or property_data.zoning,
            }
        )
