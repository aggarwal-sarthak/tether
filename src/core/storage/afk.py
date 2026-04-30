from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import AFK_COLLECTION

if TYPE_CHECKING:
    from motor.motor_asyncio import AsyncIOMotorCollection

    from src.core.bot import Tether


def _col(bot: "Tether") -> "AsyncIOMotorCollection":
    return bot.mongo.collection(AFK_COLLECTION)


async def get_afk_session(
    bot: "Tether",
    user_id: int,
) -> dict[str, Any] | None:
    """Return the first AFK session for user_id (any scope)."""
    return await _col(bot).find_one({"user_id": user_id})


async def get_global_afk_session(
    bot: "Tether",
    user_id: int,
) -> dict[str, Any] | None:
    """Return the global (guild_id=None) AFK session for user_id."""
    return await _col(bot).find_one({"user_id": user_id, "guild_id": None})


async def get_local_afk_session(
    bot: "Tether",
    user_id: int,
    guild_id: int,
) -> dict[str, Any] | None:
    """Return the local AFK session for user_id in a specific guild."""
    return await _col(bot).find_one({"user_id": user_id, "guild_id": guild_id})


async def get_afk_sessions_for_user(
    bot: "Tether",
    user_id: int,
) -> list[dict[str, Any]]:
    return await _col(bot).find({"user_id": user_id}).to_list(length=100)


async def get_afk_sessions_for_users(
    bot: "Tether",
    user_ids: list[int],
) -> list[dict[str, Any]]:
    if not user_ids:
        return []
    return await _col(bot).find({"user_id": {"$in": user_ids}}).to_list(length=1000)


async def insert_afk_session(
    bot: "Tether",
    document: dict[str, Any],
) -> None:
    await _col(bot).insert_one(document)


async def delete_all_afk_sessions(
    bot: "Tether",
    user_id: int,
) -> None:
    await _col(bot).delete_many({"user_id": user_id})


async def delete_local_afk_session(
    bot: "Tether",
    user_id: int,
    guild_id: int,
) -> None:
    await _col(bot).delete_one({"user_id": user_id, "guild_id": guild_id})


async def append_afk_log(
    bot: "Tether",
    session_id: Any,
    log_entry: dict[str, Any],
) -> None:
    await _col(bot).update_one(
        {"_id": session_id},
        {
            "$push": {
                "logs": {
                    "$each": [log_entry],
                    "$slice": -50,
                }
            }
        },
    )
