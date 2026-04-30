from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING, Any

import discord
from discord import ButtonStyle, Embed, Interaction
from discord.ext import commands
from discord.ui import Button, Select, button, select

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.embed.factory import request_embed
from src.core.storage.updatelog import set_active_updatelog
from src.core.views.announce import CreatorMethods, ModalInput, SelectOption
from src.core.views.base import TetherView

if TYPE_CHECKING:
    from src.core.bot import Tether


class UpdatelogCreator(TetherView):
    def __init__(self, *, author_id: int, ctx: commands.Context, timeout: float = 300) -> None:
        super().__init__(timeout=timeout)
        self.author_id = author_id
        self.ctx = ctx
        self.embed = self._default_embed(ctx)
        self._methods = CreatorMethods(self.embed, author_id)
        self.saved = False

        self.children[0].options = [
            SelectOption(label="Edit Author", description="Author name, icon & URL", value="author"),
            SelectOption(label="Edit Title & Description", description="Main embed text", value="message"),
            SelectOption(label="Edit Thumbnail", description="Small top-right image", value="thumbnail"),
            SelectOption(label="Edit Image", description="Large bottom image", value="image"),
            SelectOption(label="Edit Footer", description="Footer text & icon", value="footer"),
            SelectOption(label="Edit Color", description="Embed accent colour", value="color"),
            SelectOption(label="Add Field", description="Add an embed field", value="addfield"),
            SelectOption(label="Remove Field", description="Remove an embed field", value="removefield"),
            SelectOption(label="Toggle Timestamp", description="Enable or disable timestamp", value="timestamp"),
            SelectOption(label="Edit Message Content", description="Text sent above the embed", value="content"),
        ]

    @staticmethod
    def _default_embed(ctx: commands.Context) -> Embed:
        embed = request_embed(ctx=ctx, title="New Update")
        embed.description = "_ _"
        return embed

    async def interaction_check(self, interaction: Interaction) -> bool:
        return await self.owner_check(
            interaction,
            self.author_id,
            message=f"{MESSAGE_EMOJIS.failed} | This builder isn't yours.",
        )

    async def update_embed(self, interaction: Interaction) -> None:
        with suppress(discord.HTTPException):
            await interaction.message.edit(
                content=self._methods._content or None,
                embed=self.embed,
                view=self,
            )

    @select(placeholder="Edit a section...", row=0)
    async def edit_select(self, interaction: Interaction, sel: Select) -> None:
        await self._methods.callbacks[sel.values[0]](interaction)
        await self.update_embed(interaction)

    @button(label="Save", style=ButtonStyle.green, row=1)
    async def save_callback(self, interaction: Interaction, btn: Button) -> None:
        bot: Tether = interaction.client  # type: ignore[assignment]
        embed_data = self.embed.to_dict()
        await set_active_updatelog(bot, embed_data)
        self.saved = True

        for item in self.children:
            item.disabled = True

        with suppress(discord.HTTPException):
            await interaction.response.edit_message(
                content=f"{MESSAGE_EMOJIS.success} | Updatelog saved. All servers will be notified on next mod/admin command.",
                embed=None,
                view=self,
            )
        self.stop()

    @button(label="Cancel", style=ButtonStyle.red, row=1)
    async def cancel_callback(self, interaction: Interaction, btn: Button) -> None:
        with suppress(discord.HTTPException):
            await interaction.message.delete()
        self.stop()
