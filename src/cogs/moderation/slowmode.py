from __future__ import annotations

import re
import time
from collections import defaultdict, deque
from typing import TYPE_CHECKING, Deque

import discord
from discord.ext import commands, tasks

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.slowmode import (
    disable_auto_slowmode,
    enable_auto_slowmode,
    get_auto_slowmode_channels,
)
from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from src.core.bot import Tether


DURATION_PATTERN = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$")

LEVELS = [0, 5, 10, 30, 60]
ESCALATION_STEP = 1
CALM_REQUIRED = 5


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
    WINDOW_SECONDS = 10
    MIN_ADJUST_INTERVAL = 5

    def __init__(self, bot: Tether) -> None:
        self.bot = bot

        self.auto_channels: set[int] = set()

        self.message_history: dict[int, Deque[float]] = defaultdict(
            lambda: deque(maxlen=300),
        )
        self.user_window: dict[int, Deque[tuple[int, float]]] = defaultdict(
            lambda: deque(maxlen=300),
        )

        self.channel_levels: dict[int, int] = {}
        self.calm_cycles: dict[int, int] = {}
        self.ema_rate: dict[int, float] = {}
        self.last_rate: dict[int, int] = {}
        self.last_adjusted: dict[int, float] = {}

        self.monitor.start()

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        self.auto_channels.clear()

        for guild in self.bot.guilds:
            channels = await get_auto_slowmode_channels(
                self.bot,
                guild.id,
            )
            self.auto_channels.update(channels)

    def cog_unload(self) -> None:
        self.monitor.cancel()

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.guild is None or message.author.bot:
            return

        if message.channel.id not in self.auto_channels:
            return

        now = time.monotonic()

        self.message_history[message.channel.id].append(now)
        self.user_window[message.channel.id].append(
            (message.author.id, now),
        )

    def compute_metrics(
        self,
        channel_id: int,
        now: float,
    ) -> tuple[int, int]:
        timestamps = self.message_history[channel_id]
        user_data = self.user_window[channel_id]

        recent_times = [t for t in timestamps if now - t <= self.WINDOW_SECONDS]

        recent_users = {user_id for user_id, t in user_data if now - t <= self.WINDOW_SECONDS}

        return len(recent_times), len(recent_users)

    def get_target_level(self, rate: int) -> int:
        if rate > 120:
            return 4
        if rate > 80:
            return 3
        if rate > 50:
            return 2
        if rate > 30:
            return 1
        return 0

    @tasks.loop(seconds=5)
    async def monitor(self) -> None:
        now = time.monotonic()

        for channel_id in list(self.auto_channels):
            channel = self.bot.get_channel(channel_id)

            if not isinstance(channel, discord.TextChannel):
                continue

            raw_rate, unique_users = self.compute_metrics(
                channel_id,
                now,
            )

            prev_ema = self.ema_rate.get(channel_id, raw_rate)
            ema = (0.6 * raw_rate) + (0.4 * prev_ema)
            self.ema_rate[channel_id] = ema

            last_rate = self.last_rate.get(channel_id, raw_rate)
            burst = raw_rate - last_rate
            self.last_rate[channel_id] = raw_rate

            if unique_users <= 2 and raw_rate > 10:
                ema *= 1.5

            target_level = self.get_target_level(int(ema))
            current_level = self.channel_levels.get(channel_id, 0)

            last_adjust = self.last_adjusted.get(channel_id, 0)
            if now - last_adjust < self.MIN_ADJUST_INTERVAL:
                continue

            new_level = current_level

            if target_level > current_level:
                step = 2 if burst > 20 else ESCALATION_STEP
                new_level = min(
                    current_level + step,
                    len(LEVELS) - 1,
                )
                self.calm_cycles[channel_id] = 0

            elif target_level < current_level:
                calm = self.calm_cycles.get(channel_id, 0) + 1
                self.calm_cycles[channel_id] = calm

                if calm >= CALM_REQUIRED:
                    new_level = max(current_level - 1, 0)
                    self.calm_cycles[channel_id] = 0
                else:
                    continue

            else:
                self.calm_cycles[channel_id] = 0
                continue

            if new_level == current_level:
                continue

            try:
                await channel.edit(
                    slowmode_delay=LEVELS[new_level],
                )
                self.channel_levels[channel_id] = new_level
                self.last_adjusted[channel_id] = now
            except discord.Forbidden:
                continue

    @commands.hybrid_group(
        name="slowmode",
        description="Manage slowmode settings.",
        invoke_without_command=True,
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(2, 10)
    async def slowmode(
        self,
        ctx: commands.Context,
        duration: str,
        channels: commands.Greedy[discord.TextChannel],
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        targets = channels or [ctx.channel]
        mode_lower = duration.lower()

        success: list[str] = []
        failed: list[str] = []

        if mode_lower in {"off", "0"}:
            for channel in targets:
                await disable_auto_slowmode(
                    self.bot,
                    ctx.guild.id,
                    channel.id,
                )
                self.auto_channels.discard(channel.id)

                try:
                    await channel.edit(slowmode_delay=0)
                    success.append(channel.mention)
                except discord.Forbidden:
                    failed.append(channel.mention)

            embed = request_embed(ctx=ctx, title="Slowmode Disabled")

            if success:
                embed.add_field(
                    name="Disabled",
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
            return

        seconds = parse_duration(duration)

        if seconds is None or seconds > 21600:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Duration",
                description="Use `auto`, `off`, or duration like `10m`, `1h30m`.",
            )

            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        for channel in targets:
            await disable_auto_slowmode(
                self.bot,
                ctx.guild.id,
                channel.id,
            )
            self.auto_channels.discard(channel.id)

            try:
                await channel.edit(slowmode_delay=seconds)
                success.append(channel.mention)
            except discord.Forbidden:
                failed.append(channel.mention)

        embed = request_embed(
            ctx=ctx,
            title="Manual Slowmode Set",
            description=f"Slowmode set to `{seconds}` seconds.",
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

    @slowmode.command(
        name="auto",
        description="Enable adaptive slowmode.",
    )
    async def slowmode_auto(
        self,
        ctx: commands.Context,
        channels: commands.Greedy[discord.TextChannel],
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        targets = channels or [ctx.channel]

        success: list[str] = []
        failed: list[str] = []

        for channel in targets:
            result = await enable_auto_slowmode(
                self.bot,
                ctx.guild.id,
                channel.id,
            )

            if not result:
                failed.append(f"{channel.mention} (limit reached)")
                continue

            self.auto_channels.add(channel.id)
            success.append(channel.mention)

        embed = request_embed(ctx=ctx, title="Adaptive Slowmode Updated")

        if success:
            embed.add_field(
                name="Enabled",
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

    @slowmode.command(
        name="list",
        description="List adaptive slowmode channels.",
    )
    async def slowmode_list(
        self,
        ctx: commands.Context,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        channel_ids = await get_auto_slowmode_channels(
            self.bot,
            ctx.guild.id,
        )

        if not channel_ids:
            embed = request_embed(
                ctx=ctx,
                title="Adaptive Slowmode",
                description="No channels are using adaptive slowmode.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        mentions = [ctx.guild.get_channel(cid).mention for cid in channel_ids if ctx.guild.get_channel(cid)]

        embed = request_embed(
            ctx=ctx,
            title="Adaptive Slowmode Channels",
        )

        embed.add_field(
            name="Enabled In",
            value="\n".join(mentions),
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: Tether) -> None:
    await bot.add_cog(Slowmode(bot))
