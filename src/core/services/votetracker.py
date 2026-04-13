from __future__ import annotations

from typing import Any

import asyncio

import aiohttp

from src.config.env import VOTE_TRACKER_API


class VoteTrackerClient:
    BASE_URL = "https://developer.votetracker.bot/api"

    def __init__(self, integration_id: str) -> None:
        self._integration_id = integration_id
        self._session = aiohttp.ClientSession(
            headers={"Authorization": f"Bearer {VOTE_TRACKER_API}"},
            connector=aiohttp.TCPConnector(
                limit=50,
                ttl_dns_cache=300,
            ),
        )

    async def close(self) -> None:
        await self._session.close()

    async def _get(self, endpoint: str, **params: Any) -> Any | None:
        try:
            async with self._session.get(
                f"{self.BASE_URL}/{endpoint}",
                params={k: v for k, v in params.items() if v is not None} or None,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.json()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return None

    async def get_votes(
        self,
        *,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> dict[str, Any]:
        response = await self._get(
            f"v1/integrations/{self._integration_id}/votes",
            limit=limit,
            cursor=cursor,
        )
        if not response:
            return {"items": [], "next_cursor": None, "has_next": False}
        return response

    async def get_all_votes(self, *, limit: int = 100) -> list[dict[str, Any]]:
        all_items: list[dict[str, Any]] = []
        cursor: str | None = None

        while True:
            page = await self.get_votes(limit=limit, cursor=cursor)
            all_items.extend(page.get("items", []))

            if not page.get("has_next"):
                break
            cursor = page.get("next_cursor")
            if not cursor:
                break

        return all_items
