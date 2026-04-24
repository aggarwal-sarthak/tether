from __future__ import annotations

from contextlib import suppress

import discord
from discord.ext import commands

from src.constants.views import DEFAULT_TIMEOUT
from src.core.utils.send import send_msg


class TetherView(discord.ui.View):
    def __init__(self, *, timeout: float = DEFAULT_TIMEOUT) -> None:
        super().__init__(timeout=timeout)
        self.message: discord.Message | None = None

    async def _disable_all(self) -> None:
        for item in self.children:
            item.disabled = True

    async def owner_check(
        self,
        interaction: discord.Interaction,
        owner_id: int,
        *,
        message: str = "This interaction is not for you.",
    ) -> bool:
        """Return True if interaction.user matches owner_id, otherwise deny and return False."""
        if interaction.user.id != owner_id:
            await interaction.response.send_message(message, ephemeral=True)
            return False
        return True

    async def on_timeout(self) -> None:
        await self._disable_all()
        if self.message:
            with suppress(discord.HTTPException):
                await self.message.edit(view=self)

    async def send(
        self,
        ctx: commands.Context,
        *,
        embed: discord.Embed | None = None,
        content: str | None = None,
        ephemeral: bool = True,
    ) -> None:
        msg = await send_msg(
            ctx,
            embed=embed,
            content=content,
            view=self,
            ephemeral=ephemeral,
        )
        if msg is not None:
            self.message = msg
        elif ctx.interaction:
            self.message = await ctx.interaction.original_response()
