from __future__ import annotations

import asyncio
import logging

from ..models import Property, ScrapeResult, SourceStatus
from ..scrapers import CivicSourceScraper, NYCOpenDataScraper, PACountyScraper
from ..store import CacheStore

logger = logging.getLogger(__name__)


class ScrapeService:
    def __init__(self, store: CacheStore) -> None:
        self.store = store
        self.scrapers = [
            NYCOpenDataScraper(),
            CivicSourceScraper(),
            PACountyScraper(),
        ]

    async def fetch(
        self,
        state: str | None = None,
        distress_type: str | None = None,
        county: str | None = None,
        *,
        overwrite_cache: bool = True,
    ) -> tuple[list[Property], list[SourceStatus]]:
        results = await asyncio.gather(
            *[
                self._safe_scrape(scraper, state=state, distress_type=distress_type, county=county)
                for scraper in self.scrapers
            ]
        )
        properties = [prop for result in results for prop in result.data]
        statuses = [result.status for result in results]
        key = self.store.make_key(state, distress_type, county)
        if overwrite_cache:
            self.store.set(key, properties, statuses)
        return properties, statuses

    async def startup_checks(self) -> None:
        for scraper in self.scrapers:
            check = getattr(scraper, "startup_check", None)
            if check is None:
                continue
            try:
                await check()
            except Exception:
                logger.exception("%s startup check failed", scraper.name)

    async def _safe_scrape(self, scraper, **filters) -> ScrapeResult:
        try:
            return await scraper.scrape(**filters)
        except Exception as exc:  # pragma: no cover - intentionally defensive around remote HTML
            logger.exception("%s scraper failed", scraper.name)
            return ScrapeResult(
                data=[],
                status=SourceStatus(name=scraper.name, status="error", count=0, error=str(exc)),
            )
