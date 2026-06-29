from __future__ import annotations

import asyncio
import random

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.moderation import check_hierarchy
from src.core.utils.send import defer_interaction, send_msg


class FunDrag(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="fundrag",
        description="Randomly drag a member across voice channels",
        ignore_extra=False,
    )
    @require_permissions(author=["move_members"], bot=["move_members"])
    @hybrid_cooldown(1, 300)
    async def fundrag(
        self,
        ctx: commands.Context,
        member: discord.Member,
        count: int | None = None,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        if not await check_hierarchy(ctx, member):
            return

        count = 10 if count is None else count

        if count < 1 or count > 10:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Count",
                description=f"{MESSAGE_EMOJIS.failed} Count must be between 1 and 10.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        if not member.voice or not member.voice.channel:
            embed = request_embed(
                ctx=ctx,
                title="Member Not Connected",
                description=f"{MESSAGE_EMOJIS.failed} That member is not connected to a voice channel.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        me = ctx.guild.me
        if me is None:
            return

        voice_channels = [
            channel
            for channel in ctx.guild.voice_channels
            if not isinstance(channel, discord.StageChannel)
            and channel.permissions_for(me).move_members
            and channel.permissions_for(me).connect
        ]

        if len(voice_channels) < 2:
            embed = request_embed(
                ctx=ctx,
                title="Insufficient Channels",
                description=f"{MESSAGE_EMOJIS.failed} Not enough accessible voice channels to perform this action.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        successful_moves = 0

        for _ in range(count):
            if not member.voice:
                break

            current_channel = member.voice.channel

            available_channels = [channel for channel in voice_channels if channel.id != current_channel.id]

            if not available_channels:
                break

            target_channel = random.choice(available_channels)

            try:
                await member.move_to(target_channel)
                successful_moves += 1
            except (discord.Forbidden, discord.HTTPException):
                break

            await asyncio.sleep(random.uniform(1.2, 2.0))

        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} FunDrag Executed",
        )
        embed.add_field(
            name="Member",
            value=f"{member} (`{member.id}`)",
            inline=False,
        )
        embed.add_field(
            name="Moderator",
            value=f"{ctx.author} (`{ctx.author.id}`)",
            inline=False,
        )
        embed.add_field(
            name="Moves Completed",
            value=str(successful_moves),
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(FunDrag(bot))
