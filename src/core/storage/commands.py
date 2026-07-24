from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from discord.ext import commands
    from motor.motor_asyncio import AsyncIOMotorCollection


def command_category(command: "commands.Command") -> str:
    if command.cog is None:
        return "other"
    parts = command.cog.__module__.split(".")
    return parts[2].lower() if len(parts) >= 3 else "other"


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

    async def is_category_enabled(self, guild_id: int | None, category: str) -> bool:
        if guild_id is None:
            return True

        doc = await self._col.find_one(
            {"_id": guild_id},
            {"disabled_categories": 1, "_id": 0},
        )
        if doc is None:
            return True

        return category not in doc.get("disabled_categories", [])

    async def disable_category(self, guild_id: int, category: str) -> None:
        await self._col.update_one(
            {"_id": guild_id},
            {"$addToSet": {"disabled_categories": category}},
            upsert=True,
        )

    async def enable_category(self, guild_id: int, category: str) -> None:
        await self._col.update_one(
            {"_id": guild_id},
            {"$pull": {"disabled_categories": category}},
        )
