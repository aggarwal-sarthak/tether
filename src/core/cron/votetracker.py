from __future__ import annotations

import logging
from datetime import datetime, timezone

from src.constants.emojis import SYSTEM_EMOJIS

log = logging.getLogger(__name__)


class VoteTrackerSync:
    def __init__(self, bot) -> None:
        self.bot = bot

    async def sync(self) -> None:
        votes = await self.bot.votetracker.get_all_votes()
        if not votes:
            log.debug(f"[{SYSTEM_EMOJIS.failed}]: No votes")
            return

        users = self.bot.mongo.collection("users")
        webhooks = self.bot.mongo.collection("processed_webhooks")
        synced = skipped = 0

        for vote in votes:
            user_id_raw = vote.get("voter_platform_id")
            voted_at = vote.get("voted_at")
            expires_at = vote.get("expires_at")
            idempotency_key = vote.get("id")

            try:
                user_id = int(user_id_raw)
            except (TypeError, ValueError):
                log.warning(
                    f"[{SYSTEM_EMOJIS.failed}]: Sync skipped {user_id_raw}",
                )
                continue

            result = await webhooks.update_one(
                {"_id": idempotency_key},
                {"$setOnInsert": {
                    "event_type": "VOTE_CREATED",
                    "processed_at": datetime.now(tz=timezone.utc),
                }},
                upsert=True,
            )
            if not result.upserted_id:
                skipped += 1
                continue

            await users.update_one(
                {"_id": user_id},
                {
                    "$inc": {"vote_count": 1},
                    "$set": {
                        "last_vote_at": voted_at,
                        "last_vote_expires": expires_at,
                    },
                    "$setOnInsert": {
                        "first_vote_at": voted_at,
                    },
                },
                upsert=True,
            )

            synced += 1

        log.info(f"[{SYSTEM_EMOJIS.success}]: Vote sync complete: {synced} synced, {skipped} skipped.")
