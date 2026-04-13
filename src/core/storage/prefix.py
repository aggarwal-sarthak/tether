from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.bot import Tether

from src.core.storage.base import get_guild_field, set_guild_field, unset_guild_field


async def get_guild_prefix(bot: "Tether", guild_id: int) -> str | None:
    value = await get_guild_field(bot, guild_id, "prefix")
    return value if isinstance(value, str) else None


async def set_guild_prefix(
    bot: "Tether",
    guild_id: int,
    prefix: str,
) -> None:
    await set_guild_field(bot, guild_id, "prefix", prefix)


async def clear_guild_prefix(bot: "Tether", guild_id: int) -> None:
    await unset_guild_field(bot, guild_id, "prefix")
