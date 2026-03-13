from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg
from src.core.views.afk import AfkView

if TYPE_CHECKING:
    import discord
    from motor.motor_asyncio import AsyncIOMotorCollection

log = logging.getLogger(__name__)


class Afk(commands.Cog):
    def __init__(
        self,
        bot: commands.Bot,
        afk_collection: AsyncIOMotorCollection,
    ) -> None:
        self.bot = bot
        self.afks = afk_collection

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
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        existing = await self.afks.find_one({"user_id": ctx.author.id})

        if existing:
            embed = request_embed(
                ctx=ctx,
                title="AFK Already Active",
            )
            embed.add_field(
                name="Info",
                value="You already have an active AFK session.",
                inline=False,
            )

            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        embed = request_embed(
            ctx=ctx,
            title="AFK Setup",
        )

        embed.add_field(
            name="Reason",
            value=reason or "No reason provided.",
            inline=False,
        )

        view = AfkView(
            author_id=ctx.author.id,
            reason=reason or "AFK",
            afk_collection=self.afks,
            guild_id=ctx.guild.id if ctx.guild else None,
        )

        await send_msg(
            ctx,
            embed=embed,
            view=view,
            ephemeral=ctx.interaction is not None,
        )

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
            sessions = await self.afks.find({"user_id": message.author.id}).to_list(length=None)
        except Exception:
            log.exception("Failed to query AFK sessions for user %s", message.author.id)
            return

        if not sessions:
            return

        global_session = next(
            (s for s in sessions if s["guild_id"] is None),
            None,
        )

        if global_session:
            logs = global_session.get("logs", [])
            try:
                await self.afks.delete_many({"user_id": message.author.id})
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
                await self.afks.delete_one(
                    {
                        "user_id": message.author.id,
                        "guild_id": message.guild.id,
                    }
                )
            except Exception:
                log.exception("Failed to delete local AFK session for user %s", message.author.id)
                return

        ctx = await self.bot.get_context(message)

        embed = request_embed(
            ctx=ctx,
            title="AFK Disabled",
        )

        if logs:
            lines = []
            for log in logs[:10]:
                link = f"https://discord.com/channels/{log['guild_id']}/{log['channel_id']}/{log['message_id']}"
                lines.append(f"<@{log['author_id']}> in <#{log['channel_id']}>\n[Jump to message]({link})")

            embed.description = "\n\n".join(lines)
        else:
            embed.description = "No mentions while you were AFK."

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )

    async def _handle_mentions(self, message: discord.Message) -> None:
        if not message.mentions:
            return

        mentioned_ids = [u.id for u in message.mentions]

        try:
            sessions = await self.afks.find({"user_id": {"$in": mentioned_ids}}).to_list(length=None)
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
                "preview": message.content[:150],
            }

            try:
                await self.afks.update_one(
                    {"_id": session["_id"]},
                    {
                        "$push": {
                            "logs": {
                                "$each": [log_entry],
                                "$slice": -50,
                            }
                        }
                    },
                )
            except Exception:
                log.exception("Failed to log AFK mention for session %s", session.get("_id"))
                continue

            embed = request_embed(
                ctx=ctx,
                title="User is AFK",
                description=f"<@{user_id}> is currently AFK: {session['reason']}",
            )

            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Afk(bot, bot.mongo.collection("afks")))
