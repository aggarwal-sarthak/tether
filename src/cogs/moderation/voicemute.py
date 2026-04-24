from __future__ import annotations

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.utils.moderation import voice_mute_action
from src.core.utils.send import defer_interaction


class VoiceMute(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="voicemute",
        description="Server mute one or more members in voice channels",
        ignore_extra=False,
    )
    @require_permissions(author=["mute_members"], bot=["mute_members"])
    @hybrid_cooldown(1, 10)
    async def voicemute(
        self,
        ctx: commands.Context,
        members: commands.Greedy[commands.MemberConverter],
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)
        if ctx.guild is None:
            return
        await voice_mute_action(ctx, list(members), mute=True, reason=reason)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VoiceMute(bot))
