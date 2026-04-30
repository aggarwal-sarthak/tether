from __future__ import annotations

from typing import Any
from urllib.parse import quote

import asyncio

import aiohttp

from src.config.env import HENRIK_API_KEY


class HenrikClient:
    BASE_URL = "https://api.henrikdev.xyz/valorant"

    def __init__(
        self,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        self._external_session = session is not None

        headers = {"Authorization": HENRIK_API_KEY} if HENRIK_API_KEY else {}
        self._session = session or aiohttp.ClientSession(
            headers=headers,
            connector=aiohttp.TCPConnector(
                limit=100,
                ttl_dns_cache=300,
            ),
        )

    async def close(self) -> None:
        if not self._external_session:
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
                data = await resp.json()
                return data if isinstance(data, dict) else None
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return None

    async def get_account(
        self,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v2/account/{quote(name, safe='')}/{quote(tag, safe='')}")

    async def get_account_by_puuid(
        self,
        puuid: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v2/by-puuid/account/{quote(puuid, safe='')}")

    async def get_mmr(
        self,
        region: str,
        platform: str,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v3/mmr/{quote(region, safe='')}/{quote(platform, safe='')}/{quote(name, safe='')}/{quote(tag, safe='')}")

    async def get_stored_matches(
        self,
        region: str,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v1/stored-matches/{quote(region, safe='')}/{quote(name, safe='')}/{quote(tag, safe='')}")

    async def get_match_details(
        self,
        region: str,
        match_id: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v4/match/{quote(region, safe='')}/{quote(match_id, safe='')}")

    async def get_store(
        self,
    ) -> dict[str, Any] | None:
        return await self._get("/v2/store-featured")
