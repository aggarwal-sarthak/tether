from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.bot import Tether

from src.core.storage.base import get_guild_field, set_guild_field, unset_guild_field


async def get_guild_aliases(bot: "Tether", guild_id: int) -> dict[str, str]:
    value = await get_guild_field(bot, guild_id, "aliases")
    return value if isinstance(value, dict) else {}


async def set_guild_alias(bot: "Tether", guild_id: int, name: str, target: str) -> None:
    await set_guild_field(bot, guild_id, f"aliases.{name}", target)


async def remove_guild_alias(bot: "Tether", guild_id: int, name: str) -> bool:
    aliases = await get_guild_aliases(bot, guild_id)
    if name not in aliases:
        return False

    await unset_guild_field(bot, guild_id, f"aliases.{name}")
    return True
