from __future__ import annotations

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.utils.moderation import apply_channel_permission
from src.core.utils.send import defer_interaction


class ChannelVisibility(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="hide",
        description="Hide one or more channels",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(2, 10)
    async def hide(
        self,
        ctx: commands.Context,
        channels: commands.Greedy[discord.TextChannel],
    ) -> None:
        await defer_interaction(ctx)
        if ctx.guild is None:
            return
        await apply_channel_permission(
            ctx,
            list(channels) or [ctx.channel],
            title="Channels Hidden",
            success_label="Hidden",
            permission="view_channel",
            value=False,
        )

    @commands.hybrid_command(
        name="unhide",
        description="Unhide one or more channels",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(2, 10)
    async def unhide(
        self,
        ctx: commands.Context,
        channels: commands.Greedy[discord.TextChannel],
    ) -> None:
        await defer_interaction(ctx)
        if ctx.guild is None:
            return
        await apply_channel_permission(
            ctx,
            list(channels) or [ctx.channel],
            title="Channels Unhidden",
            success_label="Unhidden",
            permission="view_channel",
            value=None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ChannelVisibility(bot))
