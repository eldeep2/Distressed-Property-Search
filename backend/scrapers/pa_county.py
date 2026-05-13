from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from ..models import Property, ScrapeResult
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


COUNTY_SOURCES = {
    "Monroe": "https://www.monroecountypa.gov/departments/tax-claim",
    "Pike": "https://www.pikepa.org/government/tax_claim/index.php",
    "Wayne": "https://taxservices.waynecountypa.gov/",
}

WAYNE_PORTAL_PATHS = (
    "",
    "/SaleLists/PrivateSaleList",
    "/SaleLists/RepositorySaleList",
)


class PACountyScraper(BaseScraper):
    name = "pa_county"

    async def scrape(
        self,
        state: str | None = None,
        distress_type: str | None = None,
        county: str | None = None,
    ) -> ScrapeResult:
        if state and state.upper() != "PA":
            return self._skipped("source only covers Pennsylvania")
        if distress_type and distress_type != "tax_lien":
            return self._skipped("PA Tax Claim Bureau pages cover tax claim sales")

        requested = county.lower().replace(" county", "").strip() if county else None
        targets = {
            name: url
            for name, url in COUNTY_SOURCES.items()
            if requested is None or name.lower() == requested
        }
        if not targets:
            return self._skipped("requested Pennsylvania county is not configured")

        all_properties: list[Property] = []
        failures: list[str] = []
        for county_name, url in targets.items():
            if county_name == "Wayne":
                properties, failed_pages = await self._scrape_wayne_portal(url)
                all_properties.extend(properties)
                if failed_pages:
                    failures.extend(f"Wayne {page}" for page in failed_pages)
                continue

            response = await self._get(url)
            if response is None:
                failures.append(county_name)
                continue
            properties = self._parse_county_page(response.text, county_name, str(response.url))
            self._log_page_debug_if_empty(response.text, county_name, str(response.url), len(properties))
            all_properties.extend(properties)

        status = "success" if not failures else "warning"
        error = f"Unavailable counties: {', '.join(failures)}" if failures else None
        return ScrapeResult(
            data=all_properties,
            status=self._status(status, len(all_properties), error),
        )

    async def _scrape_wayne_portal(self, base_url: str) -> tuple[list[Property], list[str]]:
        properties: list[Property] = []
        failures: list[str] = []
        for path in WAYNE_PORTAL_PATHS:
            page_url = urljoin(base_url, path)
            response = await self._get(page_url)
            if response is None:
                failures.append(path or "/")
                continue
            page_properties = self._parse_county_page(response.text, "Wayne", str(response.url))
            self._log_page_debug_if_empty(response.text, "Wayne", str(response.url), len(page_properties))
            properties.extend(page_properties)
        return properties, failures

    def _parse_county_page(self, html: str, county_name: str, base_url: str) -> list[Property]:
        soup = BeautifulSoup(html, "html.parser")
        properties: list[Property] = []
        for table in soup.select("table"):
            headers = self._table_headers(table)
            for row in table.select("tr"):
                cells = row.find_all(["td", "th"])
                if len(cells) < 2:
                    continue
                values = [self._text(cell) for cell in cells]
                if self._is_header_or_filter_row(values, headers):
                    continue
                if not self._has_property_signal(" ".join(headers + values)):
                    continue

                property_data = self._property_from_row(headers, values, row, county_name, base_url)
                if property_data:
                    properties.append(property_data)

        properties.extend(self._parse_property_lists(soup, county_name, base_url))

        return properties

    def _property_from_row(
        self,
        headers: list[str],
        values: list[str],
        row: Tag,
        county_name: str,
        base_url: str,
    ) -> Property | None:
        row_map = self._row_map(headers, values)
        parcel_id = self._value(
            row_map,
            values,
            ["parcel", "parcel id", "tax map", "map", "pin", "control number"],
            fallback_index=0,
        )
        address = self._value(
            row_map,
            values,
            ["address", "property address", "location", "site address"],
            fallback_index=None,
        )
        if not address and parcel_id:
            address = f"Parcel {parcel_id}"
        if not address or address.lower() in {"address", "property", "tax map"}:
            return None

        opening_bid = self._parse_money(
            self._value(
                row_map,
                values,
                ["sale price", "upset price", "bid", "minimum bid", "amount"],
                fallback_index=None,
            )
            or " ".join(values)
        )
        owner_name = self._value(row_map, values, ["owner name", "owner"], fallback_index=None)

        return Property(
            parcel_id=parcel_id,
            address=address,
            county=county_name,
            state="PA",
            distress_type="tax_lien",
            source=self.name,
            opening_bid=opening_bid,
            owner_name=owner_name,
            auction_date=self._parse_date(" ".join(values)),
            source_url=self._row_link(row, base_url) or base_url,
            fetched_at=datetime.now(UTC),
        )

    def _parse_property_lists(
        self,
        soup: BeautifulSoup,
        county_name: str,
        base_url: str,
    ) -> list[Property]:
        properties: list[Property] = []
        for item in soup.select("li"):
            text = self._text(item)
            if not self._has_property_signal(text):
                continue
            parcel_id = self._extract_parcel_id(text)
            amount = self._parse_money(text)
            if not parcel_id and amount is None:
                continue
            if parcel_id is None and len(text.split()) < 4:
                continue
            address = f"Parcel {parcel_id}" if parcel_id else text[:120]
            properties.append(
                Property(
                    parcel_id=parcel_id,
                    address=address,
                    county=county_name,
                    state="PA",
                    distress_type="tax_lien",
                    source=self.name,
                    opening_bid=amount,
                    auction_date=self._parse_date(text),
                    source_url=self._first_href(item, base_url) or base_url,
                    fetched_at=datetime.now(UTC),
                )
            )
        return properties

    @staticmethod
    def _table_headers(table: Tag) -> list[str]:
        headers = [BaseScraper._text(cell).lower() for cell in table.select("thead tr:first-child th")]
        if headers:
            return headers
        first_row = table.select_one("tr")
        if not first_row:
            return []
        cells = first_row.find_all(["th", "td"])
        values = [BaseScraper._text(cell).lower() for cell in cells]
        header_signals = ("parcel", "tax map", "owner", "address", "sale price", "control number")
        return values if any(signal in " ".join(values) for signal in header_signals) else []

    @staticmethod
    def _is_header_or_filter_row(values: list[str], headers: list[str]) -> bool:
        lowered = [value.lower() for value in values]
        if headers and lowered == headers:
            return True
        joined = " ".join(lowered)
        return not joined.strip() or "no data to display" in joined or "page size" in joined

    @staticmethod
    def _has_property_signal(text: str) -> bool:
        lowered = text.lower()
        return any(
            term in lowered
            for term in (
                "parcel",
                "tax map",
                "control number",
                "owner name",
                "sale price",
                "upset price",
                "minimum bid",
                "property",
                "block",
                "lot",
            )
        )

    @staticmethod
    def _extract_parcel_id(text: str) -> str | None:
        patterns = [
            r"(?:parcel|tax map|map|pin)\s*(?:id|number|no\.?|#)?\s*[:#]?\s*([A-Za-z0-9\-./]+)",
            r"\b\d{2}-\d-\d{4}-\d{4}\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                candidate = match.group(1) if match.groups() else match.group(0)
                if re.search(r"\d", candidate):
                    return candidate
        return None

    def _log_page_debug_if_empty(
        self,
        html: str,
        county_name: str,
        url: str,
        parsed_count: int,
    ) -> None:
        if parsed_count > 0:
            return
        soup = BeautifulSoup(html, "html.parser")
        title = self._text(soup.title) if soup.title else "untitled"
        excerpt = " ".join(html[:200].split())
        logger.warning(
            "PA parser found no parcel data for %s at %s; title=%r; body_start=%r",
            county_name,
            url,
            title,
            excerpt,
        )

    @staticmethod
    def _row_map(headers: list[str], values: list[str]) -> dict[str, str]:
        if not headers or len(headers) != len(values):
            return {}
        return {header: value for header, value in zip(headers, values)}

    @staticmethod
    def _value(
        row_map: dict[str, str],
        values: list[str],
        keys: list[str],
        fallback_index: int | None,
    ) -> str | None:
        for key in keys:
            for header, value in row_map.items():
                if key in header and value:
                    return value
        if fallback_index is not None and len(values) > fallback_index:
            return values[fallback_index]
        return None

    @staticmethod
    def _row_link(row, base_url: str) -> str | None:
        link = row.find("a", href=True)
        if link:
            return urljoin(base_url, link["href"])
        return None
