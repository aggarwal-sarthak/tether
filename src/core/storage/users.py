from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import USER_COLLECTION

if TYPE_CHECKING:
    from motor.motor_asyncio import AsyncIOMotorCollection

    from src.core.bot import Tether


def _col(bot: "Tether") -> "AsyncIOMotorCollection":
    return bot.mongo.collection(USER_COLLECTION)


async def ensure_user_indexes(bot: "Tether") -> None:
    await _col(bot).create_index("no_prefix", sparse=True)


async def get_user_valorant(bot: "Tether", user_id: int) -> dict[str, Any] | None:
    doc = await _col(bot).find_one({"_id": user_id}, {"_id": 0, "valorant": 1})
    return doc.get("valorant") if doc else None


async def set_user_valorant(bot: "Tether", user_id: int, data: dict[str, Any]) -> None:
    await _col(bot).update_one(
        {"_id": user_id},
        {"$set": {"valorant": data}},
        upsert=True,
    )


async def unset_user_valorant(bot: "Tether", user_id: int) -> bool:
    result = await _col(bot).update_one(
        {"_id": user_id},
        {"$unset": {"valorant": ""}},
    )
    return result.modified_count > 0


async def load_noprefix_users(bot: "Tether") -> set[int]:
    ids: set[int] = set()
    async for doc in _col(bot).find({"no_prefix": True}, {"_id": 1}):
        ids.add(doc["_id"])
    return ids


async def set_user_noprefix(bot: "Tether", user_id: int, *, enabled: bool) -> None:
    await _col(bot).update_one(
        {"_id": user_id},
        {"$set": {"no_prefix": enabled}},
        upsert=True,
    )


async def get_user_vote_balance(bot: "Tether", user_id: int) -> tuple[int, int]:
    """Return (vote_count, used_votes). Balance = vote_count - used_votes."""
    doc = await _col(bot).find_one({"_id": user_id}, {"vote_count": 1, "used_votes": 1})
    if not doc:
        return 0, 0
    return doc.get("vote_count", 0), doc.get("used_votes", 0)


async def spend_votes(bot: "Tether", user_id: int, amount: int) -> bool:
    """Atomically spend votes. Returns False if insufficient balance."""
    result = await _col(bot).update_one(
        {"_id": user_id, "$expr": {"$gte": [{"$subtract": [{"$ifNull": ["$vote_count", 0]}, {"$ifNull": ["$used_votes", 0]}]}, amount]}},
        {"$inc": {"used_votes": amount}},
    )
    return result.modified_count > 0
