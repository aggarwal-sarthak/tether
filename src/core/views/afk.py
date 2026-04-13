from __future__ import annotations

import discord
from motor.motor_asyncio import AsyncIOMotorCollection

from src.constants.views import DEFAULT_TIMEOUT
from src.core.views.base import TetherView


class AfkView(TetherView):
    def __init__(
        self,
        author_id: int,
        reason: str,
        afk_collection: AsyncIOMotorCollection,
        guild_id: int | None,
    ) -> None:
        super().__init__(timeout=DEFAULT_TIMEOUT)
        self.author_id = author_id
        self.reason = reason
        self.afks = afk_collection
        self.guild_id = guild_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.author_id

    @discord.ui.button(label="Global AFK", style=discord.ButtonStyle.primary)
    async def global_button(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        existing = await self.afks.find_one({"user_id": self.author_id})
        if existing:
            await interaction.response.send_message(
                "You already have an active AFK session.",
                ephemeral=True,
            )
            return

        document = {
            "user_id": self.author_id,
            "guild_id": None,
            "reason": self.reason,
            "started_at": discord.utils.utcnow(),
            "logs": [],
        }

        await self.afks.insert_one(document)

        await interaction.response.edit_message(
            content="Global AFK enabled.",
            view=None,
        )

    @discord.ui.button(label="Local AFK", style=discord.ButtonStyle.secondary)
    async def local_button(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        if self.guild_id is None:
            await interaction.response.send_message(
                "Local AFK can only be used in a server.",
                ephemeral=True,
            )
            return

        existing_global = await self.afks.find_one({"user_id": self.author_id, "guild_id": None})
        if existing_global:
            await interaction.response.send_message(
                "You already have a global AFK active.",
                ephemeral=True,
            )
            return

        existing_local = await self.afks.find_one({"user_id": self.author_id, "guild_id": self.guild_id})
        if existing_local:
            await interaction.response.send_message(
                "You already have a local AFK in this server.",
                ephemeral=True,
            )
            return

        document = {
            "user_id": self.author_id,
            "guild_id": self.guild_id,
            "reason": self.reason,
            "started_at": discord.utils.utcnow(),
            "logs": [],
        }

        await self.afks.insert_one(document)

        await interaction.response.edit_message(
            content="Local AFK enabled for this server.",
            view=None,
        )
