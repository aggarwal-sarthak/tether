from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque

import discord
from discord.ext import commands, tasks

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.bot import Tether
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.audit import record_audit
from src.core.storage.slowmode import (
    disable_auto_slowmode,
    enable_auto_slowmode,
    get_auto_slowmode_channels,
)
from src.core.utils.duration import parse_duration_lenient as parse_duration
from src.core.utils.send import defer_interaction, send_msg

LEVELS = [0, 5, 10, 30, 60]
ESCALATION_STEP = 1
CALM_REQUIRED = 5

EMA_ALPHA = 0.6
EMA_BETA = 0.4
SPAM_BURST_MULTIPLIER = 1.5
SPAM_USER_THRESHOLD = 2
SPAM_RATE_THRESHOLD = 10
BURST_FAST_STEP = 2
BURST_FAST_THRESHOLD = 20


class Slowmode(commands.Cog):
    WINDOW_SECONDS = 10
    MIN_ADJUST_INTERVAL = 5

    def __init__(self, bot: Tether) -> None:
        self.bot = bot

        self.auto_channels: set[int] = set()

        self.message_history: defaultdict[int, Deque[float]] = defaultdict(
            lambda: deque(maxlen=300),
        )
        self.user_window: defaultdict[int, Deque[tuple[int, float]]] = defaultdict(
            lambda: deque(maxlen=300),
        )

        self.channel_levels: dict[int, int] = {}
        self.calm_cycles: dict[int, int] = {}
        self.ema_rate: dict[int, float] = {}
        self.last_rate: dict[int, float] = {}
        self.last_adjusted: dict[int, float] = {}

    async def cog_load(self) -> None:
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

        cutoff = now - self.WINDOW_SECONDS
        while timestamps and timestamps[0] < cutoff:
            timestamps.popleft()
        while user_data and user_data[0][1] < cutoff:
            user_data.popleft()

        recent_users = {uid for uid, _ in user_data}
        return len(timestamps), len(recent_users)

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
            ema = (EMA_ALPHA * raw_rate) + (EMA_BETA * prev_ema)
            self.ema_rate[channel_id] = ema

            last_rate = self.last_rate.get(channel_id, raw_rate)
            burst = raw_rate - last_rate
            self.last_rate[channel_id] = raw_rate

            if unique_users <= SPAM_USER_THRESHOLD and raw_rate > SPAM_RATE_THRESHOLD:
                ema *= SPAM_BURST_MULTIPLIER

            target_level = self.get_target_level(int(ema))
            current_level = self.channel_levels.get(channel_id, 0)

            last_adjust = self.last_adjusted.get(channel_id, 0)
            if now - last_adjust < self.MIN_ADJUST_INTERVAL:
                continue

            new_level = current_level

            if target_level > current_level:
                step = BURST_FAST_STEP if burst > BURST_FAST_THRESHOLD else ESCALATION_STEP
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
            except (discord.Forbidden, discord.HTTPException):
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
        await defer_interaction(ctx)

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
                except (discord.Forbidden, discord.HTTPException):
                    failed.append(channel.mention)

            if success:
                await record_audit(
                    self.bot,
                    ctx.guild.id,
                    setting="slowmode",
                    action="turned off slowmode in",
                    detail=", ".join(f"#{c.name}" for c in targets),
                    actor_id=ctx.author.id,
                    actor_name=ctx.author.name,
                    source="discord",
                )

            embed = request_embed(ctx=ctx, title=f"{MESSAGE_EMOJIS.success} Slowmode Disabled")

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
                description=f"{MESSAGE_EMOJIS.failed} Use `auto`, `off`, or a duration like `10m` or `1h30m`.",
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
            except (discord.Forbidden, discord.HTTPException):
                failed.append(channel.mention)

        if success:
            await record_audit(
                self.bot,
                ctx.guild.id,
                setting="slowmode",
                action="set slowmode in",
                detail=", ".join(f"#{c.name}" for c in targets),
                actor_id=ctx.author.id,
                actor_name=ctx.author.name,
                after=f"{seconds}s",
                source="discord",
            )

        embed = request_embed(
            ctx=ctx,
            title="Manual Slowmode Set",
            description=f"{MESSAGE_EMOJIS.success} Slowmode set to `{seconds}` seconds.",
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
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(1, 10)
    async def slowmode_auto(
        self,
        ctx: commands.Context,
        channels: commands.Greedy[discord.TextChannel],
    ) -> None:
        await defer_interaction(ctx)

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

        if success:
            await record_audit(
                self.bot,
                ctx.guild.id,
                setting="slowmode",
                action="enabled",
                detail="adaptive slowmode in " + ", ".join(f"#{c.name}" for c in targets),
                actor_id=ctx.author.id,
                actor_name=ctx.author.name,
                source="discord",
            )

        embed = request_embed(ctx=ctx, title=f"{MESSAGE_EMOJIS.success} Adaptive Slowmode Updated")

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
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(1, 10)
    async def slowmode_list(
        self,
        ctx: commands.Context,
    ) -> None:
        await defer_interaction(ctx)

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
                description=f"{MESSAGE_EMOJIS.failed} No channels are using adaptive slowmode.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        mentions = [c.mention for cid in channel_ids if (c := ctx.guild.get_channel(cid))]

        if not mentions:
            embed = request_embed(
                ctx=ctx,
                title="Adaptive Slowmode",
                description=f"{MESSAGE_EMOJIS.failed} All configured channels no longer exist.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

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
