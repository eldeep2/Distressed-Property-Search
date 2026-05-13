from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routers import fetch, properties
from .services.scrape_service import ScrapeService
from .store import CacheStore

settings = get_settings()
logging.basicConfig(level=settings.log_level)

app = FastAPI(title="Distressed Property Search", version="0.1.0")
app.state.cache_store = CacheStore(ttl_hours=settings.cache_ttl_hours)
app.state.scrape_service = ScrapeService(app.state.cache_store)


@app.on_event("startup")
async def startup_checks() -> None:
    await app.state.scrape_service.startup_checks()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(properties.router, prefix="/api", tags=["properties"])
app.include_router(fetch.router, prefix="/api", tags=["fetch"])
