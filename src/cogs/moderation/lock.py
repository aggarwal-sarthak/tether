from __future__ import annotations

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.utils.moderation import apply_channel_permission
from src.core.utils.send import defer_interaction


class ChannelLock(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="lock",
        description="Lock one or more channels",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(2, 10)
    async def lock(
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
            title="Channels Locked",
            success_label="Locked",
            permission="send_messages",
            value=False,
        )

    @commands.hybrid_command(
        name="unlock",
        description="Unlock one or more channels",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(2, 10)
    async def unlock(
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
            title="Channels Unlocked",
            success_label="Unlocked",
            permission="send_messages",
            value=None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ChannelLock(bot))
