from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from src.config.env import REDEEMABLE_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


def _col(bot: "Tether"):
    return bot.mongo.collection(REDEEMABLE_COLLECTION)


async def ensure_redeemable_indexes(bot: "Tether") -> None:
    await _col(bot).create_index("expires_at")
    await _col(bot).create_index([("user_id", 1), ("type", 1)])


async def get_active_redemption(bot: "Tether", user_id: int, redeem_type: str) -> dict[str, Any] | None:
    now = datetime.now(timezone.utc)
    return await _col(bot).find_one(
        {"user_id": user_id, "type": redeem_type, "expires_at": {"$gt": now}},
    )


async def insert_redemption(bot: "Tether", user_id: int, redeem_type: str, expires_at: datetime) -> str:
    doc_id = str(uuid.uuid4())
    await _col(bot).insert_one(
        {
            "_id": doc_id,
            "user_id": user_id,
            "type": redeem_type,
            "expires_at": expires_at,
            "created_at": datetime.now(timezone.utc),
        }
    )
    return doc_id


async def get_expired_redemptions(bot: "Tether", *, limit: int = 200) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    return await _col(bot).find({"expires_at": {"$lte": now}}).to_list(length=limit)


async def delete_redemptions_by_ids(bot: "Tether", ids: list[str]) -> None:
    if not ids:
        return
    await _col(bot).delete_many({"_id": {"$in": ids}})
