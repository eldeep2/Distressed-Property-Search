from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    regrid_api_key: str | None = os.getenv("REGRID_API_KEY") or None
    cache_ttl_hours: int = int(os.getenv("CACHE_TTL_HOURS", "4"))
    request_delay_min: float = float(os.getenv("REQUEST_DELAY_MIN", "2.0"))
    request_delay_max: float = float(os.getenv("REQUEST_DELAY_MAX", "3.0"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    request_timeout_seconds: float = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "20"))
    cors_origins: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "Chrome/124.0 Safari/537.36"
)

SUPPORTED_STATES = {"NY", "NJ", "PA"}
SUPPORTED_DISTRESS_TYPES = {"tax_lien", "foreclosure", "state_surplus"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
