from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from .models import Property, SourceStatus


@dataclass
class CacheEntry:
    data: list[Property]
    created_at: datetime
    sources_status: list[SourceStatus] = field(default_factory=list)


class CacheStore:
    def __init__(self, ttl_hours: int = 4):
        self._store: dict[str, CacheEntry] = {}
        self._enrichment: dict[str, dict] = {}
        self._geocode: dict[str, tuple[float, float]] = {}
        self.ttl = timedelta(hours=ttl_hours)

    def get(self, key: str) -> list[Property] | None:
        entry = self.get_entry(key)
        return entry.data if entry else None

    def get_entry(self, key: str) -> CacheEntry | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        if datetime.now(UTC) - entry.created_at > self.ttl:
            self._store.pop(key, None)
            return None
        return entry

    def set(
        self,
        key: str,
        data: list[Property],
        sources_status: list[SourceStatus] | None = None,
    ) -> None:
        self._store[key] = CacheEntry(
            data=data,
            created_at=datetime.now(UTC),
            sources_status=sources_status or [],
        )

    def make_key(self, state: str | None, distress_type: str | None, county: str | None) -> str:
        normalized = {
            "state": (state or "ALL").strip().upper(),
            "distress_type": (distress_type or "ALL").strip().lower(),
            "county": (county or "ALL").strip().lower(),
        }
        payload = json.dumps(normalized, sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]

    def stats(self) -> dict:
        entries = list(self._store.values())
        oldest = min((entry.created_at for entry in entries), default=None)
        return {
            "keys": len(entries),
            "total_properties": sum(len(entry.data) for entry in entries),
            "oldest_entry": oldest.isoformat() if oldest else None,
            "enriched_properties": len(self._enrichment),
            "geocoded_addresses": len(self._geocode),
        }

    def find_property(self, property_id: str) -> tuple[Property, str, int] | None:
        for key, entry in self._store.items():
            for index, prop in enumerate(entry.data):
                if prop.id == property_id:
                    return prop, key, index
        return None

    def update_property(self, key: str, index: int, property_data: Property) -> None:
        entry = self._store[key]
        entry.data[index] = property_data

    def get_enrichment(self, parcel_id: str) -> dict | None:
        return self._enrichment.get(parcel_id)

    def set_enrichment(self, parcel_id: str, data: dict) -> None:
        self._enrichment[parcel_id] = data

    def get_geocode(self, address: str) -> tuple[float, float] | None:
        return self._geocode.get(address.strip().lower())

    def set_geocode(self, address: str, lat: float, lng: float) -> None:
        self._geocode[address.strip().lower()] = (lat, lng)
