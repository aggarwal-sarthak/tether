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
        )

    async def close(self) -> None:
        await self._session.close()

    async def _get(
        self,
        endpoint: str,
        params: dict[str, str] | None = None,
    ) -> Any | None:
        async with self._session.get(f"{self.BASE_URL}{endpoint}", params=params) as resp:
            if resp.status != 200:
                return None
            return await resp.json()

    async def _get_localname(self, endpoint: str) -> Any | None:
        async with self._session.get(f"{self.VALORANT_API}{endpoint}") as resp:
            if resp.status != 200:
                return None
            return await resp.json()

    async def get_card(self, card, art_style) -> dict[str, dict[str, Any]]:
        response = await self._get_localname(f"/v1/playercards/{card}")
        if not response:
            return {}
        return response.get("data", {}).get(art_style)

    async def get_title(self, title) -> dict[str, dict[str, Any]]:
        response = await self._get_localname(f"/v1/playertitles/{title}")
        return response.get("data", {}).get("titleText")

    async def get_rank_map(self) -> dict[int, str]:
        response = await self._get_localname("/v1/competitivetiers")
        if not response:
            return {}

        data = response.get("data", [])
        if not isinstance(data, list) or not data:
            return {}

        latest_tiers = data[-1].get("tiers", [])
        if not isinstance(latest_tiers, list):
            return {}

        rank_map = {}
        for tier in latest_tiers:
            if isinstance(tier, dict):
                rank = tier.get("tier")
                name = tier.get("largeIcon")
                if isinstance(rank, int) and isinstance(name, str):
                    rank_map[rank] = name

        return rank_map

    async def get_rank_url(self, rank: int) -> str | None:
        response = await self._get_localname("/v1/competitivetiers")
        if not response:
            return None

        data = response.get("data", [])
        if not isinstance(data, list) or not data:
            return None

        latest_tiers = data[-1].get("tiers", [])
        if not isinstance(latest_tiers, list):
            return None

        for tier in latest_tiers:
            if isinstance(tier, dict) and tier.get("tier") == rank:
                return tier.get("largeIcon")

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
