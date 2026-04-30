from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import UPDATELOG_COLLECTION

if TYPE_CHECKING:
    from motor.motor_asyncio import AsyncIOMotorCollection

    from src.core.bot import Tether

_DOC_ID = "active"


def _col(bot: "Tether") -> "AsyncIOMotorCollection":
    return bot.mongo.collection(UPDATELOG_COLLECTION)


async def get_active_updatelog(bot: "Tether") -> dict[str, Any] | None:
    return await _col(bot).find_one({"_id": _DOC_ID})


async def set_active_updatelog(
    bot: "Tether",
    embed_data: dict[str, Any],
) -> None:
    await _col(bot).update_one(
        {"_id": _DOC_ID},
        {"$set": {"embed_data": embed_data, "seen_guilds": []}},
        upsert=True,
    )


async def clear_active_updatelog(bot: "Tether") -> None:
    await _col(bot).delete_one({"_id": _DOC_ID})


async def mark_guild_seen(bot: "Tether", guild_id: int) -> None:
    await _col(bot).update_one(
        {"_id": _DOC_ID},
        {"$addToSet": {"seen_guilds": guild_id}},
    )


async def has_guild_seen(bot: "Tether", guild_id: int) -> bool:
    doc = await _col(bot).find_one(
        {"_id": _DOC_ID, "seen_guilds": guild_id},
        {"_id": 1},
    )
    return doc is not None
