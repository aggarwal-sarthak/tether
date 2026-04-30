from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from motor.motor_asyncio import AsyncIOMotorCollection


class GuildCommandSettings:
    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self._col = collection

    async def is_enabled(self, guild_id: int | None, command: str) -> bool:
        if guild_id is None:
            return True

        doc = await self._col.find_one(
            {"_id": guild_id},
            {"disabled_commands": 1, "_id": 0},
        )
        if doc is None:
            return True

        return command not in doc.get("disabled_commands", [])

    async def disable(self, guild_id: int, command: str) -> None:
        await self._col.update_one(
            {"_id": guild_id},
            {"$addToSet": {"disabled_commands": command}},
            upsert=True,
        )

    async def enable(self, guild_id: int, command: str) -> None:
        await self._col.update_one(
            {"_id": guild_id},
            {"$pull": {"disabled_commands": command}},
        )
