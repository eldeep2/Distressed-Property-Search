from __future__ import annotations

import logging
import warnings
from datetime import UTC, datetime

import httpx
from bs4 import BeautifulSoup, Tag

from ..models import Property, ScrapeResult
from .base_scraper import BaseScraper

warnings.filterwarnings("ignore", message="Unverified HTTPS request")
logger = logging.getLogger(__name__)


class CivicSourceScraper(BaseScraper):
    name = "civicsource"
    url = "https://www.civicsource.com/search?state=NJ&status=active"
    verify_ssl = False

    async def scrape(
        self,
        state: str | None = None,
        distress_type: str | None = None,
        county: str | None = None,
    ) -> ScrapeResult:
        if state and state.upper() != "NJ":
            return self._skipped("source only covers New Jersey")
        if distress_type and distress_type != "tax_lien":
            return self._skipped("CivicSource source covers tax lien auctions")

        response = await self._get(self.url)
        if response is None:
            return ScrapeResult(
                data=[],
                status=self._status("warning", 0, "CivicSource unavailable, blocked, or rate limited"),
            )

        soup = BeautifulSoup(response.text, "html.parser")
        listings = self._listing_nodes(soup)
        properties: list[Property] = []
        for card in listings:
            text = self._text(card)
            if not self._looks_like_listing(text):
                continue

            card_county = self._extract_county(card, text)
            if not self._county_matches(card_county, county):
                continue

            address = self._first_text(
                card,
                [
                    "[data-testid*='address']",
                    ".address",
                    ".property-address",
                    ".listing-address",
                    "h2",
                    "h3",
                    "a",
                ],
            )
            if not address:
                continue

            parcel_id = self._extract_after(text, ["Parcel", "Block/Lot", "Tax ID", "Property ID"])
            source_url = self._first_href(card, self.url) or self.url

            properties.append(
                Property(
                    parcel_id=parcel_id,
                    address=address,
                    county=card_county or "Unknown",
                    state="NJ",
                    distress_type="tax_lien",
                    source=self.name,
                    opening_bid=self._opening_bid(text),
                    auction_date=self._parse_date(text),
                    source_url=source_url,
                    fetched_at=datetime.now(UTC),
                )
            )

        return ScrapeResult(data=properties, status=self._status("success", len(properties)))

    async def _get(self, url: str, *, params: dict | None = None) -> httpx.Response | None:
        await self._sleep_between_requests()
        try:
            async with httpx.AsyncClient(
                headers=self.headers,
                follow_redirects=True,
                timeout=self.settings.request_timeout_seconds,
                verify=False,
            ) as client:
                response = await client.get(url, params=params)
                if response.status_code in {403, 429}:
                    logger.warning("%s blocked %s with %s", self.name, url, response.status_code)
                    return None
                response.raise_for_status()
                return response
        except (httpx.TimeoutException, httpx.HTTPError) as exc:
            logger.warning("%s failed for %s: %s", self.name, url, exc)
            return None

    @staticmethod
    def _listing_nodes(soup: BeautifulSoup) -> list[Tag]:
        selectors = [
            "[data-testid*='listing']",
            "[class*='listing']",
            "[class*='property']",
            "[class*='card']",
            "article",
        ]
        nodes: list[Tag] = []
        seen: set[int] = set()
        for selector in selectors:
            for node in soup.select(selector):
                ident = id(node)
                if ident not in seen:
                    nodes.append(node)
                    seen.add(ident)
        return nodes

    @staticmethod
    def _extract_after(text: str, labels: list[str]) -> str | None:
        import re

        for label in labels:
            match = re.search(rf"{label}\s*[:#]?\s*([A-Za-z0-9\-./]+)", text, re.IGNORECASE)
            if match:
                return match.group(1)
        return None

    def _extract_county(self, card: Tag, text: str) -> str:
        selected = self._first_text(card, [".county", "[data-testid*='county']"])
        if selected:
            return selected.replace("County", "").strip()
        import re

        match = re.search(r"([A-Za-z ]+)\s+County", text)
        return match.group(1).strip() if match else "Unknown"

    def _opening_bid(self, text: str) -> float | None:
        import re

        match = re.search(r"(Opening Bid|Minimum Bid|Bid)\s*[:\-\s]*\$?\s*([0-9][0-9,.]*)", text, re.I)
        return self._parse_money(match.group(2)) if match else self._parse_money(text)
