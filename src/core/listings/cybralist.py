from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.constants.emojis import SYSTEM_EMOJIS
from src.core.listings.base import BotListing

if TYPE_CHECKING:
    from src.core.bot import Tether

log = logging.getLogger(__name__)

# NOTE: docs show "api.cyrbalist" but likely typo - using "api.cybralist.com"
_STATS_API = "https://api.cybralist.com/post/stats"


class CybralistListing(BotListing):
    name = "cybralist.com"

    def __init__(self, token: str, bot_user_id: int) -> None:
        super().__init__()
        self._token = token
        self._bot_user_id = bot_user_id

    async def post_stats(self, bot: Tether) -> None:
        if not bot.user or bot.user.id != self._bot_user_id:
            return

        headers = {
            "Authorization": self._token,
            "ServerCount": str(len(bot.guilds)),
            "ShardCount": str(bot.shard_count or 1),
        }

        try:
            async with self.session.post(_STATS_API, headers=headers) as resp:
                if resp.status == 200:
                    log.info("[%s]: cybralist.com stats posted", SYSTEM_EMOJIS.success)
                else:
                    log.error(
                        "[%s]: cybralist.com stats failed %s: %s",
                        SYSTEM_EMOJIS.failed,
                        resp.status,
                        await resp.text(),
                    )
        except Exception:
            log.exception(
                "[%s]: cybralist.com stats request error", SYSTEM_EMOJIS.failed
            )
