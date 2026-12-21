from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import quote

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

    async def get_mmr_history(
        self,
        region: str,
        platform: str,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v2/mmr-history/{quote(region, safe='')}/{quote(platform, safe='')}/{quote(name, safe='')}/{quote(tag, safe='')}")

    async def get_leaderboard(
        self,
        region: str,
        platform: str,
        size: int,
        puuid: str | None = None,
    ) -> dict[str, Any] | None:
        params = {"size": str(size)}
        if puuid:
            params["puuid"] = puuid
        return await self._get(f"/v3/leaderboard/{quote(region, safe='')}/{quote(platform, safe='')}", params=params)

    async def get_status(
        self,
        region: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v1/status/{quote(region, safe='')}")

    async def get_agent_mastery(
        self,
        region: str,
        platform: str,
        name: str,
        tag: str,
        agent_id: str | None = None,
    ) -> dict[str, Any] | None:
        endpoint = f"/v1/agent-mastery/{quote(region, safe='')}/{quote(platform, safe='')}/{quote(name, safe='')}/{quote(tag, safe='')}"
        if agent_id:
            endpoint += f"/{quote(agent_id, safe='')}"
        return await self._get(endpoint)

    async def get_accolades(
        self,
        region: str,
        platform: str,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v1/accolades/{quote(region, safe='')}/{quote(platform, safe='')}/{quote(name, safe='')}/{quote(tag, safe='')}")

    async def get_premier_team(
        self,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v1/premier/{quote(name, safe='')}/{quote(tag, safe='')}")

    async def get_premier_history(
        self,
        name: str,
        tag: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v1/premier/{quote(name, safe='')}/{quote(tag, safe='')}/history")

    async def get_premier_leaderboard(
        self,
        region: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v1/premier/leaderboard/{quote(region, safe='')}")

    async def get_esports_schedule(
        self,
    ) -> dict[str, Any] | None:
        return await self._get("/v1/esports/schedule")

    async def get_queue_status(
        self,
        region: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v1/queue-status/{quote(region, safe='')}")

    async def get_version(
        self,
        region: str,
    ) -> dict[str, Any] | None:
        return await self._get(f"/v1/version/{quote(region, safe='')}")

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

    async def get_crosshair_image(
        self,
        code: str,
    ) -> bytes | None:
        try:
            async with self._session.get(
                f"{self.BASE_URL}/v1/crosshair/generate",
                params={"id": code},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200 or resp.content_type != "image/png":
                    return None
                return await resp.read()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return None

    async def get_store(
        self,
    ) -> dict[str, Any] | None:
        return await self._get("/v2/store-featured")
