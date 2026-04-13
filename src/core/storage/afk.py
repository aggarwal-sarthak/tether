from __future__ import annotations

from typing import TYPE_CHECKING

from src.config.env import AFK_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


def get_afk_collection(bot: "Tether"):
    return bot.mongo.collection(AFK_COLLECTION)

