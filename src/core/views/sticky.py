from __future__ import annotations

from typing import Protocol

import discord

from src.core.embed.factory import request_embed


class StickyLike(Protocol):
    async def _set_sticky(self, guild_id: int, channel_id: int, content: str) -> bool:
        ...


class StickyCreateModal(discord.ui.Modal, title="Create Sticky Message"):
    content = discord.ui.TextInput(
        label="Sticky Content",
        style=discord.TextStyle.paragraph,
        max_length=2000,
    )

    def __init__(self, cog: StickyLike, max_stickies_per_guild: int) -> None:
        super().__init__()
        self._cog = cog
        self._max_stickies_per_guild = max_stickies_per_guild

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return

        success = await self._cog._set_sticky(
            guild_id=interaction.guild.id,
            channel_id=interaction.channel.id,
            content=self.content.value,
        )

        if not success:
            embed = request_embed(
                interaction,
                title="Sticky Limit Reached",
                description=f"Maximum of {self._max_stickies_per_guild} sticky channels per server.",
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = request_embed(
            interaction,
            title="Sticky Created",
            description="Sticky message has been set for this channel.",
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
