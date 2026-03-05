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
            weight = vote.get("weight", 1)

            try:
                user_id = int(user_id_raw)
            except (TypeError, ValueError):
                log.warning(
                    f"[{SYSTEM_EMOJIS.failed}]: Sync skipped {user_id_raw}",
                )
                continue

            idempotency_key = f"{user_id}:{voted_at}"

            existing = await webhooks.find_one({"delivery_id": idempotency_key})
            if existing:
                skipped += 1
                continue

            await users.update_one(
                {"_id": user_id},
                {
                    "$inc": {"vote_count": weight},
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

            await webhooks.insert_one(
                {
                    "delivery_id": idempotency_key,
                    "event_type": "VOTE_CREATED",
                    "processed_at": datetime.now(tz=timezone.utc),
                }
            )

            synced += 1

        log.info(f"[{SYSTEM_EMOJIS.success}]: Vote sync complete: {synced} synced, {skipped} skipped.")
