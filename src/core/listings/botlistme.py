from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.constants.emojis import SYSTEM_EMOJIS
from src.core.listings.base import BotListing

if TYPE_CHECKING:
    from src.core.bot import Tether

log = logging.getLogger(__name__)

_STATS_API = "https://api.botlist.me/api/v1/bots/{bot_id}/stats"


class BotListMeListing(BotListing):
    name = "botlist.me"

    def __init__(self, token: str, bot_user_id: int) -> None:
        super().__init__()
        self._token = token
        self._bot_user_id = bot_user_id

    async def post_stats(self, bot: Tether) -> None:
        if not bot.user or bot.user.id != self._bot_user_id:
            return

        payload = {
            "server_count": len(bot.guilds),
            "shard_count": bot.shard_count or 1,
        }
        headers = {"authorization": self._token, "Content-Type": "application/json"}

        try:
            async with self.session.post(
                _STATS_API.format(bot_id=bot.user.id),
                json=payload,
                headers=headers,
            ) as resp:
                if resp.status == 200:
                    log.info("[%s]: botlist.me stats posted", SYSTEM_EMOJIS.success)
                else:
                    log.error(
                        "[%s]: botlist.me stats failed %s: %s",
                        SYSTEM_EMOJIS.failed,
                        resp.status,
                        await resp.text(),
                    )
        except Exception:
            log.exception("[%s]: botlist.me stats request error", SYSTEM_EMOJIS.failed)
