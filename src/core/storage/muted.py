from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import GUILD_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether


def _col(bot: "Tether"):
    return bot.mongo.collection(GUILD_COLLECTION)


async def get_muted_config(bot: "Tether", guild_id: int) -> dict[str, Any]:
    doc = await _col(bot).find_one({"_id": guild_id}, {"muted": 1, "_id": 0})
    return (doc or {}).get("muted", {})


async def set_muted_config(
    bot: "Tether",
    guild_id: int,
    *,
    role_id: int,
    category_id: int | None = None,
    text_id: int | None = None,
    voice_id: int | None = None,
) -> None:
    payload: dict[str, Any] = {"muted.role": role_id}
    if category_id is not None:
        payload["muted.category"] = category_id
    if text_id is not None:
        payload["muted.text"] = text_id
    if voice_id is not None:
        payload["muted.voice"] = voice_id

    await _col(bot).update_one(
        {"_id": guild_id},
        {"$set": payload},
        upsert=True,
    )
