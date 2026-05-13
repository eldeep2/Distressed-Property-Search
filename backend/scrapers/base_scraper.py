from __future__ import annotations

import asyncio
import logging
import random
import re
from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Iterable
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup, Tag

from ..config import USER_AGENT, get_settings
from ..models import Property, ScrapeResult, SourceName, SourceStatus

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    name: SourceName
    verify_ssl = True

    def __init__(self) -> None:
        self.settings = get_settings()
        self.headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/json"}

    @abstractmethod
    async def scrape(
        self,
        state: str | None = None,
        distress_type: str | None = None,
        county: str | None = None,
    ) -> ScrapeResult:
        raise NotImplementedError

    async def _sleep_between_requests(self) -> None:
        await asyncio.sleep(
            random.uniform(self.settings.request_delay_min, self.settings.request_delay_max)
        )

    async def _get(self, url: str, *, params: dict | None = None) -> httpx.Response | None:
        await self._sleep_between_requests()
        try:
            async with httpx.AsyncClient(
                headers=self.headers,
                follow_redirects=True,
                timeout=self.settings.request_timeout_seconds,
                verify=self.verify_ssl,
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

    def _status(self, status: str, count: int = 0, error: str | None = None) -> SourceStatus:
        return SourceStatus(name=self.name, status=status, count=count, error=error)

    def _skipped(self, reason: str) -> ScrapeResult:
        return ScrapeResult(data=[], status=self._status("skipped", 0, reason))

    @staticmethod
    def _text(node: Tag | None) -> str:
        return " ".join(node.get_text(" ", strip=True).split()) if node else ""

    @staticmethod
    def _first_text(root: Tag, selectors: Iterable[str]) -> str:
        for selector in selectors:
            found = root.select_one(selector)
            text = BaseScraper._text(found)
            if text:
                return text
        return ""

    @staticmethod
    def _first_href(root: Tag, base_url: str) -> str | None:
        link = root.select_one("a[href]")
        if not link:
            return None
        href = link.get("href")
        return urljoin(base_url, href) if href else None

    @staticmethod
    def _parse_money(text: str) -> float | None:
        match = re.search(r"\$?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", text.replace("\xa0", " "))
        if not match:
            return None
        try:
            return float(match.group(1).replace(",", ""))
        except ValueError:
            return None

    @staticmethod
    def _parse_date(text: str) -> date | None:
        candidates = [
            "%m/%d/%Y",
            "%m-%d-%Y",
            "%Y-%m-%d",
            "%B %d, %Y",
            "%b %d, %Y",
        ]
        cleaned = " ".join(text.replace("\xa0", " ").split())
        for pattern in candidates:
            match = re.search(r"([A-Za-z]{3,9}\s+\d{1,2},\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4}-\d{1,2}-\d{1,2})", cleaned)
            if match:
                try:
                    return datetime.strptime(match.group(1), pattern).date()
                except ValueError:
                    continue
        return None

    @staticmethod
    def _county_matches(found_county: str, requested: str | None) -> bool:
        if not requested:
            return True
        normalized_found = found_county.lower().replace(" county", "").strip()
        normalized_requested = requested.lower().replace(" county", "").strip()
        return normalized_found == normalized_requested

    @staticmethod
    def _looks_like_listing(text: str) -> bool:
        lowered = text.lower()
        return any(term in lowered for term in ("parcel", "auction", "bid", "property", "block", "lot"))
