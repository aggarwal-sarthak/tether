from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import aiohttp

if TYPE_CHECKING:
    from src.core.bot import Tether


class BotListing(ABC):
    """Base class for bot list platform integrations."""

    name: str

    def __init__(self) -> None:
        self._session: aiohttp.ClientSession | None = None

    @property
    def session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession()
        return self._session

    async def post_stats(self, bot: Tether) -> None:
        """Post server/shard count. Override if platform supports it."""

    async def heartbeat(self, bot: Tether) -> None:
        """Send a liveness ping. Override if platform supports it."""

    async def update_page(self, bot: Tether) -> None:
        """Update bot page content. Override if platform supports it."""

    async def close(self) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None
