from __future__ import annotations

import re

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

DURATION_PATTERN = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$")


def parse_duration(value: str) -> int | None:
    if value.isdigit():
        return int(value)

    match = DURATION_PATTERN.fullmatch(value.lower())
    if not match:
        return None

    hours, minutes, seconds = match.groups()

    total = 0

    if hours:
        total += int(hours) * 3600
    if minutes:
        total += int(minutes) * 60
    if seconds:
        total += int(seconds)

    return total


class Slowmode(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="slowmode",
        description="Set slowmode for one or more channels.",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(2, 10)
    async def slowmode(
        self,
        ctx: commands.Context,
        duration: str,
        channels: commands.Greedy[discord.TextChannel],
    ) -> None:
        if ctx.guild is None:
            return

        seconds = parse_duration(duration)

        if seconds is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Duration",
                description="Use formats like `30s`, `10m`, `1h30m`, or `0` to disable.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        if seconds > 21600:
            embed = request_embed(
                ctx=ctx,
                title="Duration Too Long",
                description="Maximum slowmode is 6 hours.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        targets = channels or [ctx.channel]

        success = []
        failed = []

        for channel in targets:
            try:
                await channel.edit(slowmode_delay=seconds)
                success.append(channel.mention)
            except discord.Forbidden:
                failed.append(channel.mention)

        embed = request_embed(
            ctx=ctx,
            title="Slowmode Updated",
        )

        if success:
            embed.add_field(
                name="Updated",
                value=", ".join(success),
                inline=False,
            )

        if failed:
            embed.add_field(
                name="Failed",
                value=", ".join(failed),
                inline=False,
            )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Slowmode(bot))
