from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

from src.config.env import (
    BOT_USER_ID,
    BOTLISTME_TOKEN,
    CYBRALIST_TOKEN,
    DISCORDBOTLIST_TOKEN,
    DISCORDBOTSGG_TOKEN,
    DISCORDFORGEORG_TOKEN,
    DISCORDSCOM_TOKEN,
    TOPGG_TOKEN,
)
from src.core.listings.base import BotListing
from src.core.listings.botlistme import BotListMeListing
from src.core.listings.cybralist import CybralistListing
from src.core.listings.discordbotlist import DiscordBotListListing
from src.core.listings.discordbotsgg import DiscordBotsGGListing
from src.core.listings.discordforge import DiscordForgeListing
from src.core.listings.discordscom import DiscordsComListing
from src.core.listings.topgg import TopGGListing

if TYPE_CHECKING:
    from src.core.bot import Tether

log = logging.getLogger(__name__)


class ListingRegistry:
    def __init__(self, listings: list[BotListing]) -> None:
        self._listings = listings

    async def post_stats(self, bot: Tether) -> None:
        await asyncio.gather(
            *(listing.post_stats(bot) for listing in self._listings),
            return_exceptions=True,
        )

    async def update_pages(self, bot: Tether) -> None:
        await asyncio.gather(
            *(listing.update_page(bot) for listing in self._listings),
            return_exceptions=True,
        )

    async def heartbeat(self, bot: Tether) -> None:
        await asyncio.gather(
            *(listing.heartbeat(bot) for listing in self._listings),
            return_exceptions=True,
        )

    async def close(self) -> None:
        await asyncio.gather(
            *(listing.close() for listing in self._listings),
            return_exceptions=True,
        )


def build_registry() -> ListingRegistry:
    listings: list[BotListing] = []

    if TOPGG_TOKEN:
        listings.append(TopGGListing(token=TOPGG_TOKEN, bot_user_id=BOT_USER_ID))

    if DISCORDBOTLIST_TOKEN:
        listings.append(
            DiscordBotListListing(token=DISCORDBOTLIST_TOKEN, bot_user_id=BOT_USER_ID)
        )

    if DISCORDBOTSGG_TOKEN:
        listings.append(
            DiscordBotsGGListing(token=DISCORDBOTSGG_TOKEN, bot_user_id=BOT_USER_ID)
        )

    if BOTLISTME_TOKEN:
        listings.append(
            BotListMeListing(token=BOTLISTME_TOKEN, bot_user_id=BOT_USER_ID)
        )

    if CYBRALIST_TOKEN:
        listings.append(
            CybralistListing(token=CYBRALIST_TOKEN, bot_user_id=BOT_USER_ID)
        )

    if DISCORDSCOM_TOKEN:
        listings.append(
            DiscordsComListing(token=DISCORDSCOM_TOKEN, bot_user_id=BOT_USER_ID)
        )

    if DISCORDFORGEORG_TOKEN:
        listings.append(
            DiscordForgeListing(token=DISCORDFORGEORG_TOKEN, bot_user_id=BOT_USER_ID)
        )

    return ListingRegistry(listings)
