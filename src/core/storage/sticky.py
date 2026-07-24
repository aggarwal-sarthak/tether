from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import GUILD_COLLECTION
from src.core.storage.base import set_guild_field, unset_guild_field

if TYPE_CHECKING:
    from src.core.bot import Tether


MAX_STICKIES_PER_GUILD = 5


def _col(bot: "Tether"):
    return bot.mongo.collection(GUILD_COLLECTION)


async def iter_sticky_documents(bot: "Tether"):
    async for doc in _col(bot).find(
        {"stickies": {"$exists": True}},
        {"_id": 1, "stickies": 1},
    ):
        yield doc


async def save_sticky(
    bot: "Tether",
    guild_id: int,
    channel_id: int,
    sticky_data: dict[str, Any],
) -> None:
    await set_guild_field(bot, guild_id, f"stickies.{channel_id}", sticky_data)


async def set_sticky_active(
    bot: "Tether",
    guild_id: int,
    channel_id: int,
    active: bool,
) -> None:
    await set_guild_field(bot, guild_id, f"stickies.{channel_id}.is_active", active)


async def remove_sticky(
    bot: "Tether",
    guild_id: int,
    channel_id: int,
) -> None:
    await unset_guild_field(bot, guild_id, f"stickies.{channel_id}")
