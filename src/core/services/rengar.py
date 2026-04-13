from __future__ import annotations

import asyncio
from typing import Any, TypedDict

import aiohttp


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
                limit=100,
                ttl_dns_cache=300,
            ),
        )
        self._stats_cache: dict[str, RengarStats] = {}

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

    async def get_stats(
        self,
        name: str,
        tag: str,
    ) -> RengarStats | None:
        cache_key = f"{name}:{tag}"
        if cache_key in self._stats_cache:
            return self._stats_cache[cache_key]

        response = await self._get(f"/stats/{name}/{tag}")
        if not response:
            return None

        try:
            matches = int(response.get("matches", 0))
            kills = int(response.get("kills", 0))
            deaths = int(response.get("deaths", 0))
            assists = int(response.get("assists", 0))
            kd = float(response.get("kd", 0.0))
            acs = int(response.get("acs", 0))
            adr = int(response.get("adr", 0))
            hs = float(response.get("hs", 0.0))
        except (TypeError, ValueError):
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

        self._stats_cache[cache_key] = stats
        return stats
