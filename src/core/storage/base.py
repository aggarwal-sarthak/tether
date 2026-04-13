from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import GUILD_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


async def get_guild_field(
    bot: "Tether",
    guild_id: int,
    field: str,
) -> Any:
    collection = bot.mongo.collection(GUILD_COLLECTION)
    doc = await collection.find_one({"_id": guild_id}, {"_id": 0, field: 1})
    if not doc:
        return None
    keys = field.split(".")
    value = doc
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


async def set_guild_field(
    bot: "Tether",
    guild_id: int,
    field: str,
    value: Any,
) -> None:
    collection = bot.mongo.collection(GUILD_COLLECTION)
    await collection.update_one(
        {"_id": guild_id},
        {"$set": {field: value}},
        upsert=True,
    )


async def unset_guild_field(
    bot: "Tether",
    guild_id: int,
    field: str,
) -> None:
    collection = bot.mongo.collection(GUILD_COLLECTION)
    await collection.update_one(
        {"_id": guild_id},
        {"$unset": {field: ""}},
    )


async def push_guild_field(
    bot: "Tether",
    guild_id: int,
    field: str,
    value: Any,
) -> None:
    collection = bot.mongo.collection(GUILD_COLLECTION)
    await collection.update_one(
        {"_id": guild_id},
        {"$push": {field: value}},
        upsert=True,
    )


async def pull_guild_field(
    bot: "Tether",
    guild_id: int,
    field: str,
    match: Any,
) -> int:
    collection = bot.mongo.collection(GUILD_COLLECTION)
    result = await collection.update_one(
        {"_id": guild_id},
        {"$pull": {field: match}},
    )
    return result.modified_count


async def add_to_set_guild_field(
    bot: "Tether",
    guild_id: int,
    field: str,
    value: Any,
) -> None:
    collection = bot.mongo.collection(GUILD_COLLECTION)
    await collection.update_one(
        {"_id": guild_id},
        {"$addToSet": {field: value}},
        upsert=True,
    )
