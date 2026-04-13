from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import USER_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


def _col(bot: "Tether"):
    return bot.mongo.collection(USER_COLLECTION)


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
