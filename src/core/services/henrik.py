from __future__ import annotations

from typing import Any

import aiohttp

from src.config.env import HENRIK_API_KEY


class HenrikClient:
    BASE_URL = "https://api.henrikdev.xyz/valorant"
    VALORANT_API = "https://valorant-api.com"

    def __init__(self) -> None:
        self._session = aiohttp.ClientSession(
            headers={"Authorization": HENRIK_API_KEY},
            connector=aiohttp.TCPConnector(
                limit=100,
                ttl_dns_cache=300,
            ),
        )
        self._rank_map: dict[int, str] | None = None
        self._card_cache: dict[str, str] = {}
        self._title_cache: dict[str, str] = {}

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
        except aiohttp.ClientError:
            return None

    async def _get_localname(self, endpoint: str) -> Any | None:
        try:
            async with self._session.get(
                f"{self.VALORANT_API}{endpoint}",
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.json()
        except aiohttp.ClientError:
            return None

    async def get_rank_map(self) -> dict[int, str]:
        if self._rank_map is not None:
            return self._rank_map

        response = await self._get_localname("/v1/competitivetiers")
        if not response:
            return {}

        data = response.get("data", [])
        if not isinstance(data, list) or not data:
            return {}

        latest_tiers = data[-1].get("tiers", [])
        if not isinstance(latest_tiers, list):
            return {}

        rank_map: dict[int, str] = {}

        for tier in latest_tiers:
            if isinstance(tier, dict):
                rank = tier.get("tier")
                icon = tier.get("largeIcon")
                if isinstance(rank, int) and isinstance(icon, str):
                    rank_map[rank] = icon

        self._rank_map = rank_map
        return rank_map

    async def get_rank_url(self, rank: int) -> str | None:
        rank_map = await self.get_rank_map()
        return rank_map.get(rank)

    async def get_card(self, card: str | None, art_style: str) -> str | None:
        if not card:
            return None

        cache_key = f"{card}:{art_style}"
        if cache_key in self._card_cache:
            return self._card_cache[cache_key]

        response = await self._get_localname(f"/v1/playercards/{card}")
        if not response:
            return None

        url = response.get("data", {}).get(art_style)
        if isinstance(url, str):
            self._card_cache[cache_key] = url
            return url

        return None

    async def get_title(self, title: str | None) -> str | None:
        if not title:
            return None

        if title in self._title_cache:
            return self._title_cache[title]

        response = await self._get_localname(f"/v1/playertitles/{title}")
        if not response:
            return None

        text = response.get("data", {}).get("titleText")
        if isinstance(text, str):
            self._title_cache[title] = text
            return text

        return None

    async def get_account(
        self,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v2/account/{name}/{tag}")

    async def get_mmr(
        self,
        region: str,
        platform: str,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v3/mmr/{region}/{platform}/{name}/{tag}")

    async def get_stored_matches(
        self,
        region: str,
        name: str,
        tag: str,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {
            "mode": "competitive",
            "size": "100",
        }

        all_matches: list[dict[str, Any]] = []
        after: str | None = None

        while True:
            if after:
                params["after"] = after

            response = await self._get(
                f"/v1/stored-matches/{region}/{name}/{tag}",
                params=params,
            )

            if not response or "data" not in response:
                break

            data: list[dict[str, Any]] = response["data"]
            if not data:
                break

            current_act = data[0]["meta"]["season"]["id"]
            current_act_matches = [match for match in data if match["meta"]["season"]["id"] == current_act]

            all_matches.extend(current_act_matches)

            if len(current_act_matches) != len(data):
                break

            page = response.get("page")
            after = page.get("after") if page else None

            if not after:
                break

        return all_matches
