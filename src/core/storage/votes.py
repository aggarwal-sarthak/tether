from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from src.config.env import PROCESSED_WEBHOOK_COLLECTION, USER_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


def _users_col(bot: "Tether"):
    return bot.mongo.collection(USER_COLLECTION)


def _processed_webhooks_col(bot: "Tether"):
    return bot.mongo.collection(PROCESSED_WEBHOOK_COLLECTION)


async def mark_webhook_processed(
    bot: "Tether",
    delivery_id: str | int,
    event_type: str | None,
) -> bool:
    result = await _processed_webhooks_col(bot).update_one(
        {"_id": delivery_id},
        {
            "$setOnInsert": {
                "event_type": event_type,
                "processed_at": datetime.now(tz=timezone.utc),
            }
        },
        upsert=True,
    )
    return bool(result.upserted_id)


async def apply_webhook_vote(
    bot: "Tether",
    *,
    user_id: int,
    occurred_at: str | None,
    project_id: str | None,
    expires_at: str | None,
    streak: int | None,
    is_test: bool,
) -> None:
    now = datetime.now(tz=timezone.utc)

    await _users_col(bot).update_one(
        {"_id": user_id},
        {
            "$set": {
                "last_vote_at": occurred_at or now.isoformat(),
                "last_vote_project": project_id,
                "last_vote_expires": expires_at,
                "vote_streak": streak,
            },
            "$inc": {"vote_count": 0 if is_test else 1},
            "$setOnInsert": {"first_vote_at": occurred_at or now.isoformat()},
        },
        upsert=True,
    )


async def has_active_vote(bot: "Tether", user_id: int) -> bool:
    doc = await _users_col(bot).find_one({"_id": user_id}, {"last_vote_expires": 1})
    if not doc:
        return False
    expires_raw = doc.get("last_vote_expires")
    if not expires_raw:
        return False
    try:
        expires_at = datetime.fromisoformat(expires_raw.replace("Z", "+00:00"))
        return datetime.now(tz=timezone.utc) < expires_at
    except (ValueError, AttributeError):
        return False


async def apply_sync_vote(
    bot: "Tether",
    *,
    user_id: int,
    voted_at: str | None,
    expires_at: str | None,
) -> None:
    await _users_col(bot).update_one(
        {"_id": user_id},
        {
            "$inc": {"vote_count": 1},
            "$set": {
                "last_vote_at": voted_at,
                "last_vote_expires": expires_at,
            },
            "$setOnInsert": {"first_vote_at": voted_at},
        },
        upsert=True,
    )
