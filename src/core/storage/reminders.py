from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from src.config.env import REMINDER_COLLECTION

if TYPE_CHECKING:
    from motor.motor_asyncio import AsyncIOMotorCollection

    from src.core.bot import Tether


def _col(bot: "Tether") -> "AsyncIOMotorCollection":
    return bot.mongo.collection(REMINDER_COLLECTION)


async def ensure_reminder_indexes(bot: "Tether") -> None:
    col = _col(bot)
    # Drop legacy plain index so we can replace it with the TTL variant on same key.
    try:
        await col.drop_index("run_at_1")
    except Exception:
        pass
    await col.create_index("run_at", expireAfterSeconds=2_592_000, name="run_at_ttl")


async def get_due_reminders(bot: "Tether", *, limit: int = 200) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    return await _col(bot).find({"run_at": {"$lte": now}}).to_list(length=limit)


async def insert_reminder(bot: "Tether", reminder: dict[str, Any]) -> None:
    await _col(bot).insert_one(reminder)


async def delete_reminders_by_ids(bot: "Tether", reminder_ids: list[str]) -> None:
    if not reminder_ids:
        return
    await _col(bot).delete_many({"_id": {"$in": reminder_ids}})

