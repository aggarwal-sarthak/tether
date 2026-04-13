from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import GUILD_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


def _col(bot: "Tether"):
    return bot.mongo.collection(GUILD_COLLECTION)


async def get_guild_settings_document(bot: "Tether", guild_id: int) -> dict[str, Any]:
    doc = await _col(bot).find_one({"_id": guild_id})
    return doc or {}


async def iter_prefix_alias_documents(bot: "Tether"):
    async for doc in _col(bot).find(
        {},
        {"_id": 1, "prefix": 1, "aliases": 1},
    ):
        yield doc

