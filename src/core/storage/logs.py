from __future__ import annotations

from typing import TYPE_CHECKING

from src.core.storage.base import get_guild_field, set_guild_field, unset_guild_field

if TYPE_CHECKING:
    from src.core.bot import Tether

_FIELD = "logs"

LOG_TYPES = {
    "message_delete",
    "message_edit",
    "member_join",
    "member_leave",
    "member_ban",
    "member_unban",
    "member_kick",
    "role_create",
    "role_delete",
    "role_update",
    "channel_create",
    "channel_delete",
    "channel_update",
    "nickname_change",
    "avatar_change",
    "username_change",
    "guild_update",
    "emoji_update",
    "member_timeout",
    "member_prune",
    "voice_join",
    "voice_leave",
    "voice_move",
    "voice_server_mute",
    "voice_server_deafen",
}


async def get_log_config(bot: "Tether", guild_id: int) -> dict[str, int]:
    value = await get_guild_field(bot, guild_id, _FIELD)
    if not isinstance(value, dict):
        return {}
    return value


async def set_log_channel(bot: "Tether", guild_id: int, log_type: str, channel_id: int) -> None:
    await set_guild_field(bot, guild_id, f"{_FIELD}.{log_type}", channel_id)


async def remove_log_channel(bot: "Tether", guild_id: int, log_type: str) -> None:
    await unset_guild_field(bot, guild_id, f"{_FIELD}.{log_type}")


async def clear_log_config(bot: "Tether", guild_id: int) -> None:
    await unset_guild_field(bot, guild_id, _FIELD)
