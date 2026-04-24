from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.constants.emojis import SYSTEM_EMOJIS
from src.core.storage.votes import apply_sync_vote, mark_webhook_processed

if TYPE_CHECKING:
    from src.core.bot import Tether

log = logging.getLogger(__name__)


class VoteTrackerSync:
    def __init__(self, bot: "Tether") -> None:
        self.bot = bot

    async def sync(self) -> None:
        votes = await self.bot.votetracker.get_all_votes()
        if not votes:
            log.debug(f"[{SYSTEM_EMOJIS.failed}]: No votes")
            return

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

            if not idempotency_key:
                log.warning(f"[{SYSTEM_EMOJIS.warning}]: Sync skipped missing vote id for user {user_id}")
                continue

            if not await mark_webhook_processed(self.bot, idempotency_key, "VOTE_CREATED"):
                skipped += 1
                continue

            await apply_sync_vote(
                self.bot,
                user_id=user_id,
                voted_at=voted_at,
                expires_at=expires_at,
            )

            synced += 1

        log.info(f"[{SYSTEM_EMOJIS.success}]: Vote sync complete: {synced} synced, {skipped} skipped.")
