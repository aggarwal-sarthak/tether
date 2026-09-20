from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from bson import ObjectId
from bson.errors import InvalidId

from src.config.env import AUDIT_COLLECTION, AUDIT_RETENTION_SECONDS

if TYPE_CHECKING:
    from src.core.bot import Tether

log = logging.getLogger(__name__)


def _col(bot: "Tether"):
    return bot.mongo.collection(AUDIT_COLLECTION)


async def ensure_audit_indexes(bot: "Tether") -> None:
    # _id is an ObjectId, which is monotonic, so it doubles as the sort key and
    # the pagination cursor - no separate timestamp index or tie-breaking needed.
    await _col(bot).create_index([("guild_id", 1), ("_id", -1)])
    await _col(bot).create_index("at", expireAfterSeconds=AUDIT_RETENTION_SECONDS, name="at_ttl")


async def record_audit(
    bot: "Tether",
    guild_id: int,
    *,
    setting: str,
    action: str,
    detail: str = "",
    actor_id: int | None = None,
    actor_name: str | None = None,
    before: str | None = None,
    after: str | None = None,
    source: str = "dashboard",
) -> None:
    """
    Append one entry. Never raises.

    A failure to write history must not undo, or report as failed, the config
    change that already succeeded - the caller has committed by the time this
    runs.
    """
    try:
        await _col(bot).insert_one(
            {
                "guild_id": guild_id,
                "at": datetime.now(timezone.utc),
                "actor_id": actor_id,
                "actor_name": actor_name,
                "setting": setting,
                "action": action,
                "detail": detail,
                "before": before,
                "after": after,
                "source": source,
            }
        )
    except Exception:
        log.exception("Failed to record audit entry for guild %s (%s)", guild_id, setting)


async def get_audit_entries(
    bot: "Tether",
    guild_id: int,
    *,
    limit: int = 50,
    cursor: str | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    """Newest first. Returns (entries, next_cursor); cursor is an opaque _id."""
    query: dict[str, Any] = {"guild_id": guild_id}

    if cursor:
        try:
            query["_id"] = {"$lt": ObjectId(cursor)}
        except (InvalidId, TypeError) as exc:
            raise ValueError("Invalid cursor") from exc

    # One extra row is fetched purely to learn whether another page exists.
    docs = await _col(bot).find(query).sort("_id", -1).limit(limit + 1).to_list(length=limit + 1)

    has_more = len(docs) > limit
    docs = docs[:limit]
    next_cursor = str(docs[-1]["_id"]) if has_more and docs else None
    return docs, next_cursor


async def purge_guild_audit(bot: "Tether", guild_id: int) -> None:
    """Drop a server's history when the bot leaves it."""
    await _col(bot).delete_many({"guild_id": guild_id})
