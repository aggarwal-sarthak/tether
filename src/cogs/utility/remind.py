from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import discord
from discord.ext import commands, tasks

log = logging.getLogger(__name__)

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.embed.base import base_embed
from src.core.embed.factory import request_embed
from src.core.storage.reminders import delete_reminders_by_ids, ensure_reminder_indexes, get_due_reminders, insert_reminder
from src.core.utils.duration import parse_duration_strict as parse_duration
from src.core.utils.send import defer_interaction, send_msg
from src.core.utils.users import get_or_fetch_user

_MAX_REMINDER_SECONDS = 2_592_000  # 30 days — matches storage TTL


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


class Remind(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        await ensure_reminder_indexes(self.bot)
        self.check_reminders.start()

    def cog_unload(self) -> None:
        self.check_reminders.cancel()

    @tasks.loop(seconds=15)
    async def check_reminders(self) -> None:
        try:
            reminders = await get_due_reminders(self.bot, limit=200)
        except Exception as exc:
            log.warning("check_reminders: DB fetch failed, skipping tick: %s", exc)
            return

        if not reminders:
            return

        async def _deliver(reminder: dict[str, Any]) -> None:
            run_at = _ensure_utc(reminder["run_at"])
            created_at = _ensure_utc(reminder["created_at"])
            user = await get_or_fetch_user(self.bot, reminder["user_id"])
            if user is None:
                log.debug("Reminder user %s not found; deleting reminder", reminder["user_id"])
                return
            embed = base_embed(title="Reminder", description=reminder["message"])
            embed.add_field(name="Scheduled For", value=f"<t:{int(run_at.timestamp())}:F>", inline=False)
            embed.add_field(name="Created At", value=f"<t:{int(created_at.timestamp())}:F>", inline=False)
            try:
                await user.send(embed=embed)
            except discord.HTTPException as exc:
                log.debug("Failed to deliver reminder to %s: %s", reminder["user_id"], exc)

        await asyncio.gather(*(_deliver(r) for r in reminders), return_exceptions=True)
        with contextlib.suppress(Exception):
            await delete_reminders_by_ids(self.bot, [r["_id"] for r in reminders])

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
        await defer_interaction(ctx)

        try:
            delay = parse_duration(duration)
        except ValueError as exc:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Duration",
                description=f"{MESSAGE_EMOJIS.failed} {exc}",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        if delay > _MAX_REMINDER_SECONDS:
            embed = request_embed(
                ctx=ctx,
                title="Duration Too Long",
                description=f"{MESSAGE_EMOJIS.failed} Reminders cannot be set more than 30 days in advance.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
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

        await insert_reminder(self.bot, reminder)

        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} Reminder Set",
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
