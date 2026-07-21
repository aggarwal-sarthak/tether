from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.constants.emojis import SYSTEM_EMOJIS
from src.core.listings.base import BotListing

if TYPE_CHECKING:
    from src.core.bot import Tether

log = logging.getLogger(__name__)

_STATS_API = "https://discordforge.org/api/v1/bots/stats"
_HEARTBEAT_API = "https://discordforge.org/api/v1/bots/heartbeat"


class DiscordForgeListing(BotListing):
    name = "discordforge.org"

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
            "user_count": sum(g.member_count or 0 for g in bot.guilds),
        }
        headers = {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"}

        try:
            async with self.session.post(_STATS_API, json=payload, headers=headers) as resp:
                if resp.status == 200:
                    log.info("[%s]: discordforge.org stats posted", SYSTEM_EMOJIS.success)
                else:
                    log.error(
                        "[%s]: discordforge.org stats failed %s: %s",
                        SYSTEM_EMOJIS.failed,
                        resp.status,
                        await resp.text(),
                    )
        except Exception:
            log.exception("[%s]: discordforge.org stats request error", SYSTEM_EMOJIS.failed)

    async def heartbeat(self, bot: Tether) -> None:
        if not bot.user or bot.user.id != self._bot_user_id:
            return

        headers = {"Authorization": f"Bearer {self._token}"}

        try:
            async with self.session.post(_HEARTBEAT_API, headers=headers) as resp:
                if resp.status != 200:
                    log.error(
                        "[%s]: discordforge.org heartbeat failed %s: %s",
                        SYSTEM_EMOJIS.failed,
                        resp.status,
                        await resp.text(),
                    )
        except Exception:
            log.exception("[%s]: discordforge.org heartbeat request error", SYSTEM_EMOJIS.failed)
