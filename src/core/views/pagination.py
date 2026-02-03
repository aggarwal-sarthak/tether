from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

import discord

from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from collections.abc import Sequence

    from discord.ext import commands


class SimplePagination(discord.ui.View):
    def __init__(
        self,
        *,
        pages: Sequence[discord.Embed],
        timeout: float = 60,
    ) -> None:
        super().__init__(timeout=timeout)
        self.pages = pages
        self.index = 0
        self.message: discord.Message | None = None
        self.author_id: int | None = None

        self._sync_buttons()

    def _sync_buttons(self) -> None:
        last = len(self.pages) - 1

        self.first.disabled = self.index <= 0
        self.previous.disabled = self.index <= 0
        self.next.disabled = self.index >= last
        self.last.disabled = self.index >= last

    async def start(
        self,
        ctx: commands.Context,
        *,
        ephemeral: bool = False,
    ) -> None:
        if not self.pages:
            await send_msg(ctx, content="No data to show", ephemeral=True)
            return

        self.author_id = ctx.author.id

        msg = await send_msg(
            ctx,
            embed=self.pages[self.index],
            view=self,
            ephemeral=ephemeral,
        )

        if msg is not None:
            self.message = msg
        elif ctx.interaction:
            self.message = await ctx.interaction.original_response()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "You cannot control this pagination",
                ephemeral=True,
            )
            return False
        return True

    async def _update(self, interaction: discord.Interaction) -> None:
        self.index = max(0, min(self.index, len(self.pages) - 1))
        self._sync_buttons()

        await interaction.response.edit_message(
            embed=self.pages[self.index],
            view=self,
        )

    @discord.ui.button(label="⏮", style=discord.ButtonStyle.secondary)
    async def first(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        self.index = 0
        await self._update(interaction)

    @discord.ui.button(label="◀", style=discord.ButtonStyle.secondary)
    async def previous(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        self.index -= 1
        await self._update(interaction)

    @discord.ui.button(label="▶", style=discord.ButtonStyle.secondary)
    async def next(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        self.index += 1
        await self._update(interaction)

    @discord.ui.button(label="⏭", style=discord.ButtonStyle.secondary)
    async def last(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        self.index = len(self.pages) - 1
        await self._update(interaction)

    async def on_timeout(self) -> None:
        if self.message:
            with contextlib.suppress(discord.HTTPException):
                await self.message.edit(view=None)
