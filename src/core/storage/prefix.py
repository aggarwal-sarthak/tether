from __future__ import annotations

from typing import TYPE_CHECKING

from src.config.env import GUILD_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


async def get_guild_prefix(bot: "Tether", guild_id: int) -> str | None:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    doc = await collection.find_one(
        {"_id": guild_id},
        {"_id": 0, "prefix": 1},
    )

    return doc.get("prefix") if doc else None


async def set_guild_prefix(
    bot: "Tether",
    guild_id: int,
    prefix: str,
) -> None:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    await collection.update_one(
        {"_id": guild_id},
        {"$set": {"prefix": prefix}},
        upsert=True,
    )


async def clear_guild_prefix(bot: "Tether", guild_id: int) -> None:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    await collection.update_one(
        {"_id": guild_id},
        {"$unset": {"prefix": ""}},
    )
