from __future__ import annotations

from typing import TYPE_CHECKING

from src.config.env import GUILD_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


MAX_AUTO_CHANNELS = 5


async def get_auto_slowmode_channels(
    bot: "Tether",
    guild_id: int,
) -> list[int]:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    doc = await collection.find_one(
        {"_id": guild_id},
        {"_id": 0, "slowmode.auto_channels": 1},
    )

    if not doc:
        return []

    return doc.get("slowmode", {}).get("auto_channels", [])


async def enable_auto_slowmode(
    bot: "Tether",
    guild_id: int,
    channel_id: int,
) -> bool:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    doc = await collection.find_one(
        {"_id": guild_id},
        {"_id": 0, "slowmode.auto_channels": 1},
    )

    auto_channels: list[int] = []

    if doc:
        auto_channels = doc.get("slowmode", {}).get("auto_channels", [])

        if channel_id in auto_channels:
            return True

        if len(auto_channels) >= MAX_AUTO_CHANNELS:
            return False

    await collection.update_one(
        {"_id": guild_id},
        {"$addToSet": {"slowmode.auto_channels": channel_id}},
        upsert=True,
    )

    return True


async def disable_auto_slowmode(
    bot: "Tether",
    guild_id: int,
    channel_id: int,
) -> None:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    await collection.update_one(
        {"_id": guild_id},
        {"$pull": {"slowmode.auto_channels": channel_id}},
    )
