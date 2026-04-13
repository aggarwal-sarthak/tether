import os
import platform
import time
from collections import deque
from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

try:
    import psutil
except ImportError:
    psutil = None


COMMAND_WINDOW_SECONDS = 60


def shard_label(bot: commands.Bot) -> str:
    if not bot.shard_count:
        return "Not sharded"
    return f"{bot.shard_count}/{bot.shard_count}"


def shard_latency_label(bot: commands.Bot) -> str:
    if not bot.shard_count:
        return "N/A"
    parts: list[str] = []
    for shard_id in bot.shard_ids or []:
        shard = bot.get_shard(shard_id)
        if shard is not None:
            latency_ms = round(shard.latency * 1000)
            parts.append(f"{shard_id}: {latency_ms} ms")
    return " | ".join(parts)


def guild_shard_label(ctx: commands.Context) -> str:
    if ctx.guild is None:
        return "DM"
    return str(ctx.guild.shard_id)


def memory_usage_mb(process: psutil.Process | None) -> Optional[float]:
    if process is None:
        return None
    return round(process.memory_info().rss / 1024 / 1024, 2)


def cpu_usage_percent(process: psutil.Process | None) -> Optional[float]:
    if process is None:
        return None
    return round(process.cpu_percent(interval=None), 2)


class Stats(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.start_time = time.time()
        self.last_ready: datetime | None = None

        self.command_timestamps: deque[float] = deque()
        self.total_commands: int = 0

        self.process: psutil.Process | None = None
        if psutil is not None:
            self.process = psutil.Process(os.getpid())
            self.process.cpu_percent(interval=None)

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        self.last_ready = datetime.now(timezone.utc)

    @commands.Cog.listener()
    async def on_command(self, _: commands.Context) -> None:
        now = time.time()
        self.total_commands += 1
        self.command_timestamps.append(now)

        cutoff = now - COMMAND_WINDOW_SECONDS
        while self.command_timestamps and self.command_timestamps[0] < cutoff:
            self.command_timestamps.popleft()

    @commands.hybrid_command(
        name="stats",
        description="Show bot statistics",
        ignore_extra=False,
    )
    @require_permissions(guild_only=False)
    @hybrid_cooldown(1, 5)
    async def stats(self, ctx: commands.Context) -> None:
        start = time.perf_counter()

        message = await send_msg(
            ctx,
            content="Collecting statistics...",
            ephemeral=ctx.interaction is not None,
        )

        if ctx.interaction:
            message = await ctx.interaction.original_response()

        uptime_seconds = int(time.time() - self.start_time)
        uptime = time.strftime("%H:%M:%S", time.gmtime(uptime_seconds))

        if self.last_ready is not None:
            ts = int(self.last_ready.timestamp())
            last_ready_display = f"<t:{ts}:F> • <t:{ts}:R>"
        else:
            last_ready_display = "Unknown"

        guild_count = len(self.bot.guilds)
        user_count = sum(g.member_count or 0 for g in self.bot.guilds)

        ws_latency_ms = round(self.bot.latency * 1000, 2)
        api_latency_ms = round((time.perf_counter() - start) * 1000, 2)

        memory = memory_usage_mb(self.process)
        cpu = cpu_usage_percent(self.process)

        commands_per_minute = len(self.command_timestamps)

        embed = request_embed(
            ctx=ctx,
            title="Bot Statistics",
        )

        embed.add_field(name="Uptime", value=uptime, inline=True)
        embed.add_field(name="Last Ready", value=last_ready_display, inline=False)
        embed.add_field(
            name="Latency",
            value=f"API: `{api_latency_ms} ms`\nWS: `{ws_latency_ms} ms`",
            inline=True,
        )

        embed.add_field(name="Shards", value=shard_label(self.bot), inline=True)
        embed.add_field(
            name="Shard Latency",
            value=shard_latency_label(self.bot),
            inline=False,
        )
        embed.add_field(
            name="Current Guild Shard",
            value=guild_shard_label(ctx),
            inline=True,
        )

        embed.add_field(name="Guilds", value=guild_count, inline=True)
        embed.add_field(name="Users", value=user_count, inline=True)

        embed.add_field(
            name="Cache",
            value=f"Users: `{len(self.bot.users)}`\nChannels: `{len(list(self.bot.get_all_channels()))}`",
            inline=True,
        )

        embed.add_field(
            name="Resources",
            value=(f"Memory: `{memory} MB`\nCPU: `{cpu} %`" if memory is not None and cpu is not None else "Unavailable"),
            inline=True,
        )

        embed.add_field(
            name="Commands",
            value=f"Total: `{self.total_commands}`\nPer minute: `{commands_per_minute}`",
            inline=True,
        )

        embed.add_field(
            name="Versions",
            value=f"Python `{platform.python_version()}`\ndiscord.py `{discord.__version__}`",
            inline=False,
        )

        await message.edit(
            content=None,
            embed=embed,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Stats(bot))
