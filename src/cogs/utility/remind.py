from __future__ import annotations

import contextlib
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import discord
from discord.ext import commands, tasks

from src.constants.colors import EMBED_COLOR
from src.core.checks.cooldown import hybrid_cooldown
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

DURATION_PATTERN = re.compile(r"(\d+)([smhd])")

MULTIPLIERS = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "d": 86400,
}


def parse_duration(duration: str) -> int:
    matches = DURATION_PATTERN.findall(duration.lower())
    if not matches:
        raise ValueError("Invalid duration format")

    total = 0
    for value, unit in matches:
        total += int(value) * MULTIPLIERS[unit]

    if total <= 0:
        raise ValueError("Duration must be greater than zero")

    return total


class Remind(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.collection = bot.mongo.collection("reminders")

    async def cog_load(self) -> None:
        await self.collection.create_index("run_at")
        self.check_reminders.start()

    def cog_unload(self) -> None:
        self.check_reminders.cancel()

    @tasks.loop(seconds=15)
    async def check_reminders(self) -> None:
        now = datetime.now(timezone.utc)

        reminders = await self.collection.find({"run_at": {"$lte": now}}).to_list(length=200)

        if not reminders:
            return

        reminder_ids: list[str] = []

        for reminder in reminders:
            run_at = reminder["run_at"]
            created_at = reminder["created_at"]

            if run_at.tzinfo is None:
                run_at = run_at.replace(tzinfo=timezone.utc)

            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)

            user = self.bot.get_user(reminder["user_id"])
            if user is None:
                with contextlib.suppress(discord.HTTPException):
                    user = await self.bot.fetch_user(reminder["user_id"])

            if user:
                embed = discord.Embed(
                    title="Reminder",
                    description=reminder["message"],
                    color=EMBED_COLOR,
                    timestamp=datetime.now(timezone.utc),
                )

                embed.add_field(
                    name="Scheduled For",
                    value=f"<t:{int(run_at.timestamp())}:F>",
                    inline=False,
                )

                embed.add_field(
                    name="Created At",
                    value=f"<t:{int(created_at.timestamp())}:F>",
                    inline=False,
                )

                with contextlib.suppress(discord.HTTPException):
                    await user.send(embed=embed)

            reminder_ids.append(reminder["_id"])

        if reminder_ids:
            await self.collection.delete_many({"_id": {"$in": reminder_ids}})

    @check_reminders.before_loop
    async def before_check(self) -> None:
        await self.bot.wait_until_ready()

    @commands.hybrid_command(
        name="remind",
        description="Set a reminder",
        ignore_extra=False,
    )
    @hybrid_cooldown(1, 10)
    async def remind(
        self,
        ctx: commands.Context,
        duration: str,
        *,
        message: str,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        try:
            delay = parse_duration(duration)
        except ValueError as exc:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Duration",
                description=str(exc),
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=True,
            )
            return

        now = datetime.now(timezone.utc)
        run_at = now + timedelta(seconds=delay)

        reminder: dict[str, Any] = {
            "_id": str(uuid.uuid4()),
            "user_id": ctx.author.id,
            "guild_id": ctx.guild.id if ctx.guild else None,
            "channel_id": ctx.channel.id,
            "message": message,
            "run_at": run_at,
            "created_at": now,
        }

        await self.collection.insert_one(reminder)

        embed = request_embed(
            ctx=ctx,
            title="Reminder Set",
        )
        embed.add_field(
            name="Message",
            value=message,
            inline=False,
        )
        embed.add_field(
            name="Triggers At",
            value=f"<t:{int(run_at.timestamp())}:F>",
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Remind(bot))
