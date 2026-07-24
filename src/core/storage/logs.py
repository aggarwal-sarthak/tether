from __future__ import annotations

from typing import TYPE_CHECKING

from src.core.storage.base import get_guild_field, set_guild_field, unset_guild_field

if TYPE_CHECKING:
    from src.core.bot import Tether

_FIELD = "logs"

TYPE_LABELS: dict[str, str] = {
    "message_delete": "Message Delete",
    "message_edit": "Message Edit",
    "member_join": "Member Join",
    "member_leave": "Member Leave",
    "member_ban": "Member Ban",
    "member_unban": "Member Unban",
    "member_kick": "Member Kick",
    "member_timeout": "Member Timeout",
    "member_prune": "Member Prune",
    "nickname_change": "Nickname Change",
    "avatar_change": "Avatar Change",
    "username_change": "Username Change",
    "role_create": "Role Create",
    "role_delete": "Role Delete",
    "role_update": "Role Update",
    "channel_create": "Channel Create",
    "channel_delete": "Channel Delete",
    "channel_update": "Channel Update",
    "guild_update": "Server Update",
    "emoji_update": "Emoji Update",
    "voice_join": "Voice Join",
    "voice_leave": "Voice Leave",
    "voice_move": "Voice Move",
    "voice_server_mute": "Voice Server Mute",
    "voice_server_deafen": "Voice Server Deafen",
}

CATEGORIES: dict[str, list[str]] = {
    "Messages": ["message_delete", "message_edit"],
    "Members": ["member_join", "member_leave", "member_ban", "member_unban", "member_kick", "member_timeout", "member_prune"],
    "Profiles": ["nickname_change", "avatar_change", "username_change"],
    "Roles": ["role_create", "role_delete", "role_update"],
    "Channels": ["channel_create", "channel_delete", "channel_update"],
    "Server": ["guild_update", "emoji_update"],
    "Voice": ["voice_join", "voice_leave", "voice_move", "voice_server_mute", "voice_server_deafen"],
}

LOG_TYPES = set(TYPE_LABELS)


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
