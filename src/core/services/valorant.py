from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, Literal

import aiohttp

log = logging.getLogger(__name__)

_BASE_URL = "https://valorant-api.com"
_DEFAULT_TIMEOUT = aiohttp.ClientTimeout(total=10)
_CACHE_TTL = 21_600.0  # 6 hours — assets change only on patches
_RANK_MAP_RETRY_AFTER = 60.0
_VALID_ART_STYLES: frozenset[str] = frozenset({"smallArt", "wideArt", "largeArt"})

ArtStyle = Literal["smallArt", "wideArt", "largeArt"]


class ValorantAPIClient:
    __slots__ = (
        "_agents_cache",
        "_agents_fetched_at",
        "_card_cache",
        "_maps_cache",
        "_maps_fetched_at",
        "_rank_map",
        "_rank_map_failed_at",
        "_rank_map_lock",
        "_session",
        "_title_cache",
    )

    @property
    def session(self) -> aiohttp.ClientSession:
        return self._session

    def __init__(self) -> None:
        self._session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(
                limit_per_host=5,
                ttl_dns_cache=300,
            ),
        )
        self._rank_map: dict[int, str] | None = None
        self._rank_map_failed_at: float = 0.0
        self._rank_map_lock: asyncio.Lock = asyncio.Lock()
        self._card_cache: dict[tuple[str, str], tuple[str, float]] = {}
        self._title_cache: dict[str, tuple[str, float]] = {}
        self._agents_cache: list[dict[str, Any]] | None = None
        self._agents_fetched_at: float = 0.0
        self._maps_cache: list[dict[str, Any]] | None = None
        self._maps_fetched_at: float = 0.0

    async def close(self) -> None:
        if not self._session.closed:
            await self._session.close()

    async def __aenter__(self) -> ValorantAPIClient:
        """Return self to support async context manager usage."""
        return self

    async def __aexit__(self, *_: object) -> None:
        """Close the underlying session on context manager exit."""
        await self.close()

    def __repr__(self) -> str:
        """Return a debug-friendly representation of this client."""
        return (
            f"<ValorantAPIClient closed={self._session.closed}"
            f" card_cache={len(self._card_cache)}"
            f" title_cache={len(self._title_cache)}>"
        )

    async def _get(self, endpoint: str) -> dict[str, Any] | None:
        if not endpoint.startswith("/"):
            msg = f"endpoint must start with '/': {endpoint!r}"
            raise ValueError(msg)
        try:
            async with self._session.get(
                _BASE_URL + endpoint,
                timeout=_DEFAULT_TIMEOUT,
            ) as resp:
                if resp.status != 200:
                    log.debug("valorant-api.com %d for %s", resp.status, endpoint)
                    return None
                try:
                    return await resp.json(content_type=None)
                except (json.JSONDecodeError, aiohttp.ContentTypeError):
                    log.warning("Non-JSON response from valorant-api.com%s", endpoint)
                    return None
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            # aiohttp.ClientError covers connection/response errors;
            # asyncio.TimeoutError covers ClientTimeout expiry (not a ClientError subclass)
            log.warning("valorant-api.com request failed for %s: %s", endpoint, exc)
            return None

    async def _get_list(self, endpoint: str) -> list[dict[str, Any]]:
        response = await self._get(endpoint)
        if not response:
            return []
        data = response.get("data")
        if data is None:
            log.warning("valorant-api.com %s: missing 'data' key", endpoint)
            return []
        if not isinstance(data, list):
            log.warning("valorant-api.com %s: 'data' is %s, expected list", endpoint, type(data).__name__)
            return []
        return data

    async def _get_cached_str(
        self,
        cache: dict[str, tuple[str, float]] | dict[tuple[str, str], tuple[str, float]],
        cache_key: str | tuple[str, str],
        endpoint: str,
        *field_path: str,
    ) -> str | None:
        entry = cache.get(cache_key)  # type: ignore[arg-type]
        if entry is not None:
            value, fetched_at = entry
            if time.monotonic() - fetched_at < _CACHE_TTL:
                return value

        response = await self._get(endpoint)
        if not response:
            return None

        obj: Any = response.get("data", {})
        for key in field_path:
            if not isinstance(obj, dict):
                return None
            obj = obj.get(key)

        if isinstance(obj, str) and obj:
            cache[cache_key] = (obj, time.monotonic())  # type: ignore[index]
            return obj

        return None

    async def get_competitive_tiers(self) -> list[dict[str, Any]]:
        response = await self._get("/v1/competitivetiers")
        if not response:
            return []
        data = response.get("data")
        if data is None:
            log.warning("valorant-api.com /v1/competitivetiers: missing 'data' key")
            return []
        if not isinstance(data, list):
            log.warning(
                "valorant-api.com /v1/competitivetiers: 'data' is %s, expected list",
                type(data).__name__,
            )
            return []
        if not data:
            return []
        # valorant-api.com returns competitive tier seasons in chronological order;
        # the last entry is always the current season
        return data[-1].get("tiers", []) if isinstance(data[-1], dict) else []

    async def get_rank_map(self) -> dict[int, str]:
        if self._rank_map is not None:
            return self._rank_map

        # Avoid hammering the API while it's known to be failing
        if self._rank_map_failed_at and time.monotonic() - self._rank_map_failed_at < _RANK_MAP_RETRY_AFTER:
            return {}

        async with self._rank_map_lock:
            # Double-checked: another coroutine may have populated it while we waited
            if self._rank_map is not None:
                return self._rank_map

            tiers = await self.get_competitive_tiers()
            if not tiers:
                self._rank_map_failed_at = time.monotonic()
                return {}

            rank_map = {
                tier: icon
                for t in tiers
                if isinstance(t, dict)
                and isinstance(tier := t.get("tier"), int)
                and isinstance(icon := t.get("largeIcon"), str)
                and icon  # exclude empty-string URLs
            }

            if not rank_map:
                log.warning(
                    "Built empty rank map from %d tiers — API schema may have changed",
                    len(tiers),
                )
                self._rank_map_failed_at = time.monotonic()
                return {}

            self._rank_map = rank_map
            return self._rank_map

    async def get_rank_url(self, rank: int) -> str | None:
        rank_map = await self.get_rank_map()
        return rank_map.get(rank)

    async def get_card(self, card_id: str | None, art_style: ArtStyle) -> str | None:
        if card_id is None:
            return None
        if not card_id:
            msg = "card_id must not be empty string"
            raise ValueError(msg)
        if art_style not in _VALID_ART_STYLES:
            msg = f"art_style must be one of {_VALID_ART_STYLES}, got {art_style!r}"
            raise ValueError(msg)

        return await self._get_cached_str(
            self._card_cache,
            (card_id, art_style),
            f"/v1/playercards/{card_id}",
            art_style,
        )

    async def get_title(self, title_id: str | None) -> str | None:
        if title_id is None:
            return None
        if not title_id:
            msg = "title_id must not be empty string"
            raise ValueError(msg)

        return await self._get_cached_str(
            self._title_cache,
            title_id,
            f"/v1/playertitles/{title_id}",
            "titleText",
        )

    async def get_agents(self) -> list[dict[str, Any]]:
        if self._agents_cache is not None and time.monotonic() - self._agents_fetched_at < _CACHE_TTL:
            return self._agents_cache
        data = await self._get_list("/v1/agents")
        if data:
            self._agents_cache = data
            self._agents_fetched_at = time.monotonic()
        return data

    async def get_maps(self) -> list[dict[str, Any]]:
        if self._maps_cache is not None and time.monotonic() - self._maps_fetched_at < _CACHE_TTL:
            return self._maps_cache
        data = await self._get_list("/v1/maps")
        if data:
            self._maps_cache = data
            self._maps_fetched_at = time.monotonic()
        return data

    async def get_bundle(self, bundle_id: str) -> dict[str, Any] | None:
        if not bundle_id:
            msg = "bundle_id must not be empty"
            raise ValueError(msg)
        response = await self._get(f"/v1/bundles/{bundle_id}")
        if not response:
            return None
        data = response.get("data")
        return data if isinstance(data, dict) else None
