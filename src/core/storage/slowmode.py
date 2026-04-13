from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.bot import Tether

from src.core.storage.base import add_to_set_guild_field, get_guild_field, pull_guild_field

MAX_AUTO_CHANNELS = 5


async def get_auto_slowmode_channels(
    bot: "Tether",
    guild_id: int,
) -> list[int]:
    value = await get_guild_field(bot, guild_id, "slowmode.auto_channels")
    if not isinstance(value, list):
        return []
    return [channel_id for channel_id in value if isinstance(channel_id, int)]


async def enable_auto_slowmode(
    bot: "Tether",
    guild_id: int,
    channel_id: int,
) -> bool:
    auto_channels = await get_auto_slowmode_channels(bot, guild_id)
    if channel_id in auto_channels:
        return True
    if len(auto_channels) >= MAX_AUTO_CHANNELS:
        return False

    await add_to_set_guild_field(bot, guild_id, "slowmode.auto_channels", channel_id)

    return True


async def disable_auto_slowmode(
    bot: "Tether",
    guild_id: int,
    channel_id: int,
) -> None:
    await pull_guild_field(bot, guild_id, "slowmode.auto_channels", channel_id)
