from __future__ import annotations

import logging
from datetime import UTC, datetime

import httpx

from ..models import Property, ScrapeResult
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


BOROUGH_TO_COUNTY = {
    "1": "New York",
    "2": "Bronx",
    "3": "Kings",
    "4": "Queens",
    "5": "Richmond",
    "manhattan": "New York",
    "new york": "New York",
    "brooklyn": "Kings",
    "kings": "Kings",
    "queens": "Queens",
    "bronx": "Bronx",
    "staten island": "Richmond",
    "richmond": "Richmond",
}


class NYCOpenDataScraper(BaseScraper):
    name = "nyc_open_data"
    endpoint_candidates = [
        "https://data.cityofnewyork.us/resource/9ryd-98m4.json",
        "https://data.cityofnewyork.us/resource/fuxi-3sqm.json",
        "https://data.cityofnewyork.us/resource/9rz4-mjek.json",
    ]
    endpoint = endpoint_candidates[0]

    def __init__(self) -> None:
        super().__init__()
        self._endpoint_checked = False

    async def startup_check(self) -> None:
        await self.resolve_endpoint(log_active=True)

    async def resolve_endpoint(self, *, log_active: bool = False) -> str | None:
        for url in self.endpoint_candidates:
            await self._sleep_between_requests()
            try:
                async with httpx.AsyncClient(
                    headers=self.headers,
                    follow_redirects=True,
                    timeout=self.settings.request_timeout_seconds,
                    verify=self.verify_ssl,
                ) as client:
                    response = await client.get(url, params={"$limit": 1})
            except (httpx.TimeoutException, httpx.HTTPError) as exc:
                logger.warning("NYC Open Data endpoint check failed for %s: %s", url, exc)
                continue

            if response.status_code == 200:
                self.endpoint = url
                self._endpoint_checked = True
                if log_active:
                    logger.info("Active NYC Tax Lien Open Data endpoint: %s", url)
                return url

            logger.warning(
                "NYC Open Data endpoint candidate returned %s: %s",
                response.status_code,
                url,
            )

        self._endpoint_checked = True
        logger.warning("No active NYC Tax Lien Open Data endpoint found")
        return None

    async def scrape(
        self,
        state: str | None = None,
        distress_type: str | None = None,
        county: str | None = None,
    ) -> ScrapeResult:
        if state and state.upper() != "NY":
            return self._skipped("source only covers New York")
        if distress_type and distress_type != "tax_lien":
            return self._skipped("NYC Open Data source covers tax liens")

        if not self._endpoint_checked and await self.resolve_endpoint(log_active=False) is None:
            return ScrapeResult(
                data=[],
                status=self._status("warning", 0, "NYC Tax Lien Open Data endpoints unavailable"),
            )

        params: dict[str, str | int] = {"$limit": 500}
        response = await self._get(self.endpoint, params=params)
        if response is None:
            self._endpoint_checked = False
            replacement = await self.resolve_endpoint(log_active=False)
            if replacement:
                response = await self._get(replacement, params=params)
        if response is None:
            return ScrapeResult(
                data=[],
                status=self._status("warning", 0, "NYC Open Data unavailable or rate limited"),
            )

        rows = response.json()
        properties: list[Property] = []
        for row in rows:
            borough = self._first_value(row, "borough", "boro", "borough_name")
            county_name = BOROUGH_TO_COUNTY.get((borough or "").lower(), borough or "New York")
            if not self._county_matches(county_name, county):
                continue

            bbl = self._first_value(row, "bbl", "borough_block_lot", "bbl_number")
            if not bbl:
                bbl = self._build_bbl(row)
            address = self._first_value(
                row,
                "address",
                "property_address",
                "street_address",
                "house_number_street_name",
            )
            if not address:
                house_number = self._first_value(row, "house_number")
                street_name = self._first_value(row, "street_name")
                address = " ".join(part for part in (house_number, street_name) if part)
            if not address and bbl:
                address = f"BBL {bbl}"
            if not address:
                continue

            source_url = self.endpoint
            source_url_zola = None
            source_url_acris = None
            if bbl:
                bbl_10 = str(bbl).zfill(10)
                borough_id, block, lot = parse_bbl(bbl_10)
                source_url = f"https://propertyinformationportal.nyc.gov/parcels/parcel/{bbl_10}"
                source_url_zola = f"https://zola.planning.nyc.gov/lot/{borough_id}/{block}/{lot}"
                source_url_acris = (
                    "https://a836-acris.nyc.gov/DS/DocumentSearch/BBLResult"
                    f"?hid_borough={borough_id}&hid_block={block}&hid_lot={lot}&hid_doctype="
                )

            lien_amount = self._parse_float(
                self._first_value(row, "lien_amount", "amount", "balance_due", "total_lien_amount")
            )
            owner_name = self._first_value(row, "owner_name", "owner", "taxpayer_name")

            properties.append(
                Property(
                    parcel_id=bbl,
                    address=address,
                    city="New York",
                    county=county_name,
                    state="NY",
                    zip_code=self._first_value(row, "zip_code", "postcode", "zip"),
                    distress_type="tax_lien",
                    source=self.name,
                    lien_amount=lien_amount,
                    owner_name=owner_name or None,
                    source_url=source_url,
                    source_url_zola=source_url_zola,
                    source_url_acris=source_url_acris,
                    fetched_at=datetime.now(UTC),
                )
            )

        return ScrapeResult(
            data=properties,
            status=self._status("success", len(properties)),
        )

    @staticmethod
    def _first_value(row: dict, *keys: str) -> str | None:
        lower_map = {key.lower(): value for key, value in row.items()}
        for key in keys:
            value = lower_map.get(key.lower())
            if value is not None and str(value).strip():
                return str(value).strip()
        return None

    @staticmethod
    def _build_bbl(row: dict) -> str | None:
        borough = NYCOpenDataScraper._first_value(row, "borough", "boro")
        block = NYCOpenDataScraper._first_value(row, "block")
        lot = NYCOpenDataScraper._first_value(row, "lot")
        if not borough or not block or not lot:
            return None
        try:
            return f"{int(borough):1d}{int(block):05d}{int(lot):04d}"
        except ValueError:
            return None

    @staticmethod
    def _parse_float(value: str | None) -> float | None:
        if value is None:
            return None
        try:
            return float(str(value).replace("$", "").replace(",", "").strip())
        except ValueError:
            return None


def parse_bbl(bbl: str) -> tuple[str, str, str]:
    bbl = str(bbl).zfill(10)
    borough = bbl[0]
    block = bbl[1:6].lstrip("0") or "0"
    lot = bbl[6:10].lstrip("0") or "0"
    return borough, block, lot
