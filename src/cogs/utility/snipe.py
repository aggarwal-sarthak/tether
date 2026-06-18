from __future__ import annotations

import datetime
from collections import OrderedDict

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_MAX = 500


class Snipe(commands.Cog):
    """Snipe deleted and edited messages."""

    def __init__(self, bot: commands.Bot) -> None:
        """Initialize cog."""
        self.bot = bot
        self._snipes: OrderedDict[int, dict[str, object]] = OrderedDict()
        self._edits: OrderedDict[int, dict[str, object]] = OrderedDict()

    # ── listeners ─────────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.guild is None or message.author.bot:
            return
        self._snipes[message.channel.id] = {
            "author": message.author,
            "author_id": message.author.id,
            "content": message.content or None,
            "attachments": [a.url for a in message.attachments],
            "created_at": message.created_at,
        }
        if len(self._snipes) > _MAX:
            self._snipes.popitem(last=False)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if before.guild is None or before.author.bot or before.content == after.content:
            return
        self._edits[before.channel.id] = {
            "author": before.author,
            "author_id": before.author.id,
            "before": before.content or None,
            "after": after.content or None,
            "edited_at": after.edited_at or datetime.datetime.now(datetime.timezone.utc),
            "jump_url": after.jump_url,
        }
        if len(self._edits) > _MAX:
            self._edits.popitem(last=False)

    # ── commands ──────────────────────────────────────────────────────────────

    @commands.hybrid_group(
        name="snipe",
        invoke_without_command=True,
        description="Show the last deleted message in this channel",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def snipe(self, ctx: commands.Context) -> None:
        """Show last deleted message."""
        await defer_interaction(ctx)

        if ctx.channel is None:
            return

        data = self._snipes.get(ctx.channel.id)
        if data is None:
            embed = request_embed(
                ctx=ctx,
                title="Nothing to Snipe",
                description=f"{MESSAGE_EMOJIS.failed} No recently deleted messages found in this channel.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        created_at: datetime.datetime = data["created_at"]
        author: discord.User | discord.Member = data["author"]

        embed = request_embed(
            ctx=ctx,
            title="Sniped Message",
            description=data["content"] or "*No content*",
        )
        embed.set_author(name=str(author), icon_url=author.display_avatar.url)
        embed.add_field(name="Channel", value=ctx.channel.mention, inline=True)
        embed.add_field(name="Time", value=f"<t:{int(created_at.timestamp())}:R>", inline=True)

        attachments: list[str] = data["attachments"]
        if attachments:
            embed.add_field(name="Attachments", value="\n".join(attachments), inline=False)

        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @snipe.command(
        name="edit",
        aliases=["e"],
        description="Show the last edited message in this channel",
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def snipe_edit(self, ctx: commands.Context) -> None:
        """Show last edited message."""
        await defer_interaction(ctx)

        data = self._edits.get(ctx.channel.id)
        if data is None:
            embed = request_embed(
                ctx=ctx,
                title="Nothing to Snipe",
                description=f"{MESSAGE_EMOJIS.failed} No recently edited messages found in this channel.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        edited_at: datetime.datetime = data["edited_at"]
        author: discord.User | discord.Member = data["author"]

        embed = request_embed(ctx=ctx, title="Edit Sniped")
        embed.set_author(name=str(author), icon_url=author.display_avatar.url)
        embed.add_field(name="Before", value=data["before"] or "*No content*", inline=False)
        embed.add_field(name="After", value=data["after"] or "*No content*", inline=False)
        embed.add_field(name="Edited", value=f"<t:{int(edited_at.timestamp())}:R>", inline=True)
        embed.add_field(name="Channel", value=ctx.channel.mention, inline=True)
        embed.add_field(name="Jump", value=f"[Message]({data['jump_url']})", inline=True)

        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Snipe(bot))
