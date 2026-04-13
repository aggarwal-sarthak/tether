from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.core.bot import Tether

from src.core.storage.base import get_guild_field, set_guild_field, unset_guild_field


async def get_statusrole_config(bot: "Tether", guild_id: int) -> dict | None:
    value = await get_guild_field(bot, guild_id, "statusrole")
    return value if isinstance(value, dict) else None


async def save_statusrole_config(bot: "Tether", guild_id: int, config: dict[str, Any]) -> None:
    await set_guild_field(bot, guild_id, "statusrole", config)


async def disable_statusrole(bot: "Tether", guild_id: int) -> None:
    await set_guild_field(bot, guild_id, "statusrole.enabled", False)


async def reset_statusrole(bot: "Tether", guild_id: int) -> None:
    await unset_guild_field(bot, guild_id, "statusrole")
