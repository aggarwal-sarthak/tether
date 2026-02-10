from __future__ import annotations

from typing import TypedDict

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
        self._session = aiohttp.ClientSession()

    async def close(self) -> None:
        await self._session.close()

    async def _get(
        self,
        endpoint: str,
        params: dict[str, str] | None = None,
    ) -> dict | None:
        async with self._session.get(f"{self.BASE_URL}{endpoint}", params=params) as resp:
            if resp.status != 200:
                return None
            return await resp.json()

    async def get_stats(
        self,
        name: str,
        tag: str,
    ) -> RengarStats | None:
        response = await self._get(f"/stats/{name}/{tag}")
        if not response:
            return None

        data = response.get("data")
        if not isinstance(data, dict):
            return None

        try:
            matches = int(data.get("matches", 0))
            kills = int(data.get("kills", 0))
            deaths = int(data.get("deaths", 0))
            assists = int(data.get("assists", 0))

            kd = float(data.get("kd", 0.0))
            acs = int(data.get("acs", 0))
            adr = int(data.get("adr", 0))
            hs = float(data.get("hs", 0.0))
        except (TypeError, ValueError):
            return None

        return {
            "matches": matches,
            "kills": kills,
            "deaths": deaths,
            "assists": assists,
            "kd": round(kd, 2),
            "acs": acs,
            "adr": adr,
            "hs": round(hs, 2),
        }
