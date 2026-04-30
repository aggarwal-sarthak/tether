from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from typing import Any, TypedDict
from urllib.parse import quote

import aiohttp

_CACHE_TTL = 300.0
_CACHE_MAX = 500


class RengarStats(TypedDict):
    matches: int
    kills: int
    deaths: int
    assists: int
    kd: float
    acs: int
    adr: int
    hs: float


class RengarClient:
    BASE_URL = "https://reng.ar/api"

    def __init__(self) -> None:
        self._session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(
                limit=20,
                ttl_dns_cache=300,
            ),
        )
        self._stats_cache: OrderedDict[str, tuple[RengarStats, float]] = OrderedDict()

    async def close(self) -> None:
        await self._session.close()

    async def _get(
        self,
        endpoint: str,
        params: dict[str, str] | None = None,
    ) -> Any | None:
        try:
            async with self._session.get(
                f"{self.BASE_URL}{endpoint}",
                params=params,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.json()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return None

    def _cache_get(self, key: str) -> RengarStats | None:
        entry = self._stats_cache.get(key)
        if entry is None:
            return None
        stats, ts = entry
        if time.monotonic() - ts > _CACHE_TTL:
            del self._stats_cache[key]
            return None
        self._stats_cache.move_to_end(key)
        return stats

    def _cache_set(self, key: str, stats: RengarStats) -> None:
        if key in self._stats_cache:
            self._stats_cache.move_to_end(key)
            self._stats_cache[key] = (stats, time.monotonic())
            return
        if len(self._stats_cache) >= _CACHE_MAX:
            self._stats_cache.popitem(last=False)
        self._stats_cache[key] = (stats, time.monotonic())

    async def get_stats(
        self,
        name: str,
        tag: str,
    ) -> RengarStats | None:
        cache_key = f"{name}\x00{tag}"
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached

        response = await self._get(f"/stats/{quote(name, safe='')}/{quote(tag, safe='')}")
        if not isinstance(response, dict):
            return None

        try:
            matches = int(response.get("matches", 0))
            kills = int(response.get("kills", 0))
            deaths = int(response.get("deaths", 0))
            assists = int(response.get("assists", 0))
            kd = float(response.get("kd", 0.0))
            acs = int(float(response.get("acs", 0)))
            adr = int(float(response.get("adr", 0)))
            hs = float(response.get("hs", 0.0))
        except (TypeError, ValueError, AttributeError):
            return None

        stats: RengarStats = {
            "matches": matches,
            "kills": kills,
            "deaths": deaths,
            "assists": assists,
            "kd": round(kd, 2),
            "acs": acs,
            "adr": adr,
            "hs": round(hs, 2),
        }

        self._cache_set(cache_key, stats)
        return stats
