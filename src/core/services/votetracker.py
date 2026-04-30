from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

from src.config.env import VOTE_TRACKER_API

log = logging.getLogger(__name__)


class VoteTrackerClient:
    BASE_URL = "https://developer.votetracker.bot/api"

    def __init__(self, integration_id: str | None) -> None:
        self._integration_id = integration_id or ""
        headers = {"Authorization": f"Bearer {VOTE_TRACKER_API}"} if VOTE_TRACKER_API else {}
        self._session = aiohttp.ClientSession(
            headers=headers,
            connector=aiohttp.TCPConnector(
                limit=50,
                ttl_dns_cache=300,
            ),
        )

    async def close(self) -> None:
        await self._session.close()

    async def _get(self, endpoint: str, **kwargs: Any) -> Any | None:
        try:
            async with self._session.get(
                f"{self.BASE_URL}/{endpoint}",
                params={k: v for k, v in kwargs.items() if v is not None} or None,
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
        if not isinstance(response, dict):
            return {"items": [], "next_cursor": None, "has_next": False}
        return response

    async def get_all_votes(self, *, limit: int = 100, max_pages: int = 50) -> list[dict[str, Any]]:
        all_items: list[dict[str, Any]] = []
        cursor: str | None = None

        for _ in range(max_pages):
            page = await self.get_votes(limit=limit, cursor=cursor)
            all_items.extend(page.get("items") or [])

            if not page.get("has_next"):
                break
            cursor = page.get("next_cursor")
            if not cursor:
                log.warning("get_all_votes: has_next=True but next_cursor missing; stopping early")
                break
        else:
            log.warning("get_all_votes: hit max_pages=%d cap (%d items); results may be truncated", max_pages, len(all_items))

        return all_items
