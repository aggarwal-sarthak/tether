from __future__ import annotations

import discord
from discord.ext import commands

from src.core.checks.owner import require_owner
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.utils.text import chunk_text
from src.core.utils.users import get_or_fetch_user


class DirectMessage(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="dm",
        description="Send a direct message to a user by ID",
        ignore_extra=False,
    )
    @require_owner()
    async def dm(
        self,
        ctx: commands.Context,
        user_id: int,
        *,
        text: str,
    ) -> None:
        await defer_interaction(ctx)

        user = await get_or_fetch_user(self.bot, user_id)
        if user is None:
            embed = request_embed(ctx=ctx, title="DM Failed", description="User not found")
            await send_msg(ctx, embed=embed)
            return

        try:
            for chunk in chunk_text(text):
                await user.send(chunk)
        except (discord.Forbidden, discord.HTTPException):
            embed = request_embed(ctx=ctx, title="DM Failed", description="Cannot send DM to this user")
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="DM Sent", description=f"Message sent to `{user}` (`{user.id}`)")
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DirectMessage(bot))