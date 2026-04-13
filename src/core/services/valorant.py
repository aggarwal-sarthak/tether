from __future__ import annotations

from typing import Any

import asyncio

import aiohttp


class ValorantAPIClient:
    BASE_URL = "https://valorant-api.com"

    def __init__(self) -> None:
        self._session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(
                limit=50,
                ttl_dns_cache=300,
            ),
        )
        self._rank_map: dict[int, str] | None = None
        self._card_cache: dict[str, str] = {}
        self._title_cache: dict[str, str] = {}

    async def close(self) -> None:
        await self._session.close()

    async def _get(self, endpoint: str) -> Any | None:
        try:
            async with self._session.get(
                f"{self.BASE_URL}{endpoint}",
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.json()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return None

    async def get_competitive_tiers(self) -> list[dict[str, Any]]:
        response = await self._get("/v1/competitivetiers")
        if not response:
            return []
        data = response.get("data", [])
        return data[-1].get("tiers", []) if data else []

    async def get_rank_map(self) -> dict[int, str]:
        if self._rank_map is not None:
            return self._rank_map

        tiers = await self.get_competitive_tiers()
        if not tiers:
            return {}

        self._rank_map = {
            t["tier"]: t["largeIcon"]
            for t in tiers
            if isinstance(t, dict) and isinstance(t.get("tier"), int) and isinstance(t.get("largeIcon"), str)
        }
        return self._rank_map

    async def get_rank_url(self, rank: int) -> str | None:
        rank_map = await self.get_rank_map()
        return rank_map.get(rank)

    async def get_card(self, card_id: str | None, art_style: str) -> str | None:
        if not card_id:
            return None

        cache_key = f"{card_id}:{art_style}"
        if cache_key in self._card_cache:
            return self._card_cache[cache_key]

        response = await self._get(f"/v1/playercards/{card_id}")
        if not response:
            return None

        url = response.get("data", {}).get(art_style)
        if isinstance(url, str):
            self._card_cache[cache_key] = url
            return url

        return None

    async def get_title(self, title_id: str | None) -> str | None:
        if not title_id:
            return None

        if title_id in self._title_cache:
            return self._title_cache[title_id]

        response = await self._get(f"/v1/playertitles/{title_id}")
        if not response:
            return None

        text = response.get("data", {}).get("titleText")
        if isinstance(text, str):
            self._title_cache[title_id] = text
            return text

        return None

    async def get_agents(self) -> list[dict[str, Any]]:
        response = await self._get("/v1/agents")
        if not response:
            return []
        return response.get("data", [])

    async def get_maps(self) -> list[dict[str, Any]]:
        response = await self._get("/v1/maps")
        if not response:
            return []
        return response.get("data", [])

    async def get_bundle(self, bundle_id: str) -> dict[str, Any] | None:
        response = await self._get(f"/v1/bundles/{bundle_id}")
        if not response:
            return []
        return response.get("data", [])
