from __future__ import annotations

import logging

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.afk import (
    append_afk_log,
    delete_all_afk_sessions,
    delete_local_afk_session,
    get_afk_session,
    get_afk_sessions_for_user,
    get_afk_sessions_for_users,
)
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.afk import AfkView

log = logging.getLogger(__name__)


class Afk(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="afk",
        description="Set your AFK status.",
        ignore_extra=False,
    )
    @hybrid_cooldown(1, 10)
    @require_permissions()
    async def afk(
        self,
        ctx: commands.Context,
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)

        existing = await get_afk_session(self.bot, ctx.author.id)

        if existing:
            embed = request_embed(
                ctx=ctx,
                title="AFK Already Active",
                description=f"{MESSAGE_EMOJIS.warning} You already have an active AFK session.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        embed = request_embed(ctx=ctx, title=f"{MESSAGE_EMOJIS.success} AFK Setup")
        embed.add_field(
            name="Reason",
            value=reason or "No reason provided.",
            inline=False,
        )

        view = AfkView(
            bot=self.bot,
            author_id=ctx.author.id,
            reason=reason or "AFK",
            guild_id=ctx.guild.id if ctx.guild else None,
        )

        await send_msg(ctx, embed=embed, view=view, ephemeral=ctx.interaction is not None)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        if message.guild is None:
            return

        await self._handle_auto_disable(message)
        await self._handle_mentions(message)

    async def _handle_auto_disable(self, message: discord.Message) -> None:
        try:
            sessions = await get_afk_sessions_for_user(self.bot, message.author.id)
        except Exception:
            log.exception("Failed to query AFK sessions for user %s", message.author.id)
            return

        if not sessions:
            return

        global_session = next((s for s in sessions if s["guild_id"] is None), None)

        if global_session:
            logs = global_session.get("logs", [])
            try:
                await delete_all_afk_sessions(self.bot, message.author.id)
            except Exception:
                log.exception("Failed to delete global AFK session for user %s", message.author.id)
                return
        else:
            local_session = next(
                (s for s in sessions if s["guild_id"] == message.guild.id),
                None,
            )

            if not local_session:
                return

            logs = local_session.get("logs", [])
            try:
                await delete_local_afk_session(self.bot, message.author.id, message.guild.id)
            except Exception:
                log.exception("Failed to delete local AFK session for user %s", message.author.id)
                return

        ctx = await self.bot.get_context(message)

        embed = request_embed(ctx=ctx, title="AFK Disabled")

        if logs:
            lines = []
            for entry in logs[:10]:
                link = f"https://discord.com/channels/{entry['guild_id']}/{entry['channel_id']}/{entry['message_id']}"
                lines.append(f"<@{entry['author_id']}> in <#{entry['channel_id']}>\n[Jump to message]({link})")
            embed.description = f"{MESSAGE_EMOJIS.success} Welcome back! You had mentions while AFK:\n\n" + "\n\n".join(lines)
        else:
            embed.description = f"{MESSAGE_EMOJIS.success} Welcome back! No mentions while you were AFK."

        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    async def _handle_mentions(self, message: discord.Message) -> None:
        if not message.mentions:
            return

        mentioned_ids = [u.id for u in message.mentions]

        try:
            sessions = await get_afk_sessions_for_users(self.bot, mentioned_ids)
        except Exception:
            log.exception("Failed to query AFK sessions for mentioned users")
            return

        if not sessions:
            return

        responded_users: set[int] = set()
        ctx = await self.bot.get_context(message)

        for session in sessions:
            user_id = session["user_id"]

            if user_id in responded_users:
                continue

            is_global = session["guild_id"] is None
            is_local_match = session["guild_id"] == message.guild.id

            if not is_global and not is_local_match:
                continue

            responded_users.add(user_id)

            log_entry = {
                "guild_id": message.guild.id,
                "channel_id": message.channel.id,
                "message_id": message.id,
                "author_id": message.author.id,
                "preview": message.content[:150] + ("..." if len(message.content) > 150 else ""),
            }

            try:
                await append_afk_log(self.bot, session["_id"], log_entry)
            except Exception:
                log.exception("Failed to log AFK mention for session %s", session.get("_id"))
                continue

            embed = request_embed(
                ctx=ctx,
                title="User is AFK",
                description=f"<@{user_id}> is currently AFK: {session['reason']}",
            )

            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Afk(bot))
