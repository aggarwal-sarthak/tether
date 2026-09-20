from __future__ import annotations

import contextlib
import time
from typing import Any

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.audit import record_audit
from src.core.storage.sticky import (
    MAX_STICKIES_PER_GUILD,
    iter_sticky_documents,
    remove_sticky,
    save_sticky,
    set_sticky_active,
)
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.sticky import StickyCreateModal


class Sticky(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.cache: dict[int, dict[int, dict[str, Any]]] = {}

    async def cog_load(self) -> None:
        await self._load_stickies()

    async def _load_stickies(self) -> None:
        async for guild_doc in iter_sticky_documents(self.bot):
            guild_id = guild_doc["_id"]
            stickies = guild_doc.get("stickies", {})

            for channel_id_str, data in stickies.items():
                channel_id = int(channel_id_str)

                self.cache.setdefault(guild_id, {})[channel_id] = {
                    **data,
                    "last_message_id": None,
                    "last_sent": 0.0,
                }

    async def _set_sticky(
        self,
        guild_id: int,
        channel_id: int,
        content: str,
    ) -> bool:
        guild_cache = self.cache.setdefault(guild_id, {})

        if channel_id not in guild_cache and len(guild_cache) >= MAX_STICKIES_PER_GUILD:
            return False

        sticky_data = {
            "content": content,
            "is_active": True,
            "cooldown_seconds": 5,
        }

        guild_cache[channel_id] = {
            **sticky_data,
            "last_message_id": None,
            "last_sent": 0.0,
        }

        await save_sticky(self.bot, guild_id, channel_id, sticky_data)

        return True

    async def _set_active(
        self,
        guild_id: int,
        channel_id: int,
        active: bool,
    ) -> bool:
        data = self.cache.get(guild_id, {}).get(channel_id)
        if not data:
            return False

        data["is_active"] = active

        await set_sticky_active(self.bot, guild_id, channel_id, active)

        return True

    async def _remove_sticky(
        self,
        guild_id: int,
        channel_id: int,
    ) -> None:
        self.cache.get(guild_id, {}).pop(channel_id, None)

        await remove_sticky(self.bot, guild_id, channel_id)

    async def _move_sticky(
        self,
        guild_id: int,
        old_channel_id: int,
        new_channel_id: int,
    ) -> bool:
        guild_cache = self.cache.setdefault(guild_id, {})
        data = guild_cache.get(old_channel_id)
        if not data or new_channel_id in guild_cache:
            return False

        guild_cache[new_channel_id] = {**data, "last_message_id": None, "last_sent": 0.0}
        guild_cache.pop(old_channel_id, None)

        await remove_sticky(self.bot, guild_id, old_channel_id)
        await save_sticky(
            self.bot,
            guild_id,
            new_channel_id,
            {
                "content": data["content"],
                "is_active": data["is_active"],
                "cooldown_seconds": data.get("cooldown_seconds", 5),
            },
        )

        return True

    @commands.hybrid_group(
        name="sticky",
        invoke_without_command=True,
        description="Manage sticky messages",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_messages"])
    async def sticky(self, ctx: commands.Context) -> None:
        embed = request_embed(ctx=ctx, title="Sticky Commands")
        embed.add_field(name="Create", value="`sticky create <message>`", inline=False)
        embed.add_field(name="Pause", value="`sticky pause`", inline=False)
        embed.add_field(name="Resume", value="`sticky resume`", inline=False)
        embed.add_field(name="Remove", value="`sticky remove`", inline=False)
        embed.add_field(name="List", value="`sticky list`", inline=False)

        await send_msg(ctx, embed=embed)

    @sticky.command(name="create")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 10)
    async def create(
        self,
        ctx: commands.Context,
        *,
        content: str | None = None,
    ) -> None:
        if ctx.guild is None:
            return

        if ctx.interaction and content is None:
            await ctx.interaction.response.send_modal(
                StickyCreateModal(self, max_stickies_per_guild=MAX_STICKIES_PER_GUILD),
            )
            return

        await defer_interaction(ctx)

        if content is None:
            embed = request_embed(
                ctx=ctx,
                title="Missing Content",
                description=f"{MESSAGE_EMOJIS.failed} Provide sticky content.",
            )
            await send_msg(ctx, embed=embed)
            return

        success = await self._set_sticky(
            guild_id=ctx.guild.id,
            channel_id=ctx.channel.id,
            content=content,
        )
        if success:
            await record_audit(
                self.bot,
                ctx.guild.id,
                setting="sticky",
                action="set",
                detail=f"the sticky message in #{ctx.channel.name}",
                actor_id=ctx.author.id,
                actor_name=ctx.author.name,
                source="discord",
            )

        if not success:
            embed = request_embed(
                ctx=ctx,
                title="Sticky Limit Reached",
                description=f"{MESSAGE_EMOJIS.failed} Maximum of {MAX_STICKIES_PER_GUILD} sticky channels per server.",
            )
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="Sticky Created", description=f"{MESSAGE_EMOJIS.success} The sticky message has been set for this channel.")
        await send_msg(ctx, embed=embed)

    @sticky.command(name="pause")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 5)
    async def pause(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        success = await self._set_active(
            ctx.guild.id,
            ctx.channel.id,
            False,
        )
        if success:
            await record_audit(
                self.bot,
                ctx.guild.id,
                setting="sticky",
                action="paused",
                detail=f"the sticky message in #{ctx.channel.name}",
                actor_id=ctx.author.id,
                actor_name=ctx.author.name,
                source="discord",
            )

        if not success:
            embed = request_embed(ctx=ctx, title="No Sticky Found", description=f"{MESSAGE_EMOJIS.failed} This channel does not have a sticky message.")
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="Sticky Paused", description=f"{MESSAGE_EMOJIS.success} The sticky message in this channel has been paused.")
        await send_msg(ctx, embed=embed)

    @sticky.command(name="resume")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 5)
    async def resume(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        success = await self._set_active(
            ctx.guild.id,
            ctx.channel.id,
            True,
        )
        if success:
            await record_audit(
                self.bot,
                ctx.guild.id,
                setting="sticky",
                action="resumed",
                detail=f"the sticky message in #{ctx.channel.name}",
                actor_id=ctx.author.id,
                actor_name=ctx.author.name,
                source="discord",
            )

        if not success:
            embed = request_embed(ctx=ctx, title="No Sticky Found", description=f"{MESSAGE_EMOJIS.failed} This channel does not have a sticky message.")
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="Sticky Resumed", description=f"{MESSAGE_EMOJIS.success} The sticky message in this channel is now active.")
        await send_msg(ctx, embed=embed)

    @sticky.command(name="remove")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 5)
    async def remove(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        guild_id = ctx.guild.id
        channel_id = ctx.channel.id

        data = self.cache.get(guild_id, {}).get(channel_id)

        if not data:
            embed = request_embed(ctx=ctx, title="No Sticky Found", description=f"{MESSAGE_EMOJIS.failed} This channel does not have a sticky message.")
            await send_msg(ctx, embed=embed)
            return

        if data.get("last_message_id"):
            with contextlib.suppress(discord.HTTPException):
                msg = await ctx.channel.fetch_message(data["last_message_id"])
                await msg.delete()

        await self._remove_sticky(guild_id, channel_id)
        await record_audit(
            self.bot,
            guild_id,
            setting="sticky",
            action="removed",
            detail=f"the sticky message in #{ctx.channel.name}",
            actor_id=ctx.author.id,
            actor_name=ctx.author.name,
            source="discord",
        )

        embed = request_embed(ctx=ctx, title="Sticky Removed", description=f"{MESSAGE_EMOJIS.success} The sticky message has been removed from this channel.")
        await send_msg(ctx, embed=embed)

    @sticky.command(name="list")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 5)
    async def list(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        guild_cache = self.cache.get(ctx.guild.id)

        if not guild_cache:
            embed = request_embed(ctx=ctx, title="No Stickies Found", description=f"{MESSAGE_EMOJIS.failed} This server has no active sticky messages.")
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="Sticky Messages")

        for channel_id, data in guild_cache.items():
            channel = ctx.guild.get_channel_or_thread(channel_id)
            channel_display = channel.mention if channel else f"`{channel_id}`"

            status = "Active" if data["is_active"] else "Paused"
            cooldown = data["cooldown_seconds"]

            embed.add_field(
                name=channel_display,
                value=f"Status: **{status}**\nCooldown: **{cooldown}s**",
                inline=False,
            )

        await send_msg(ctx, embed=embed)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return

        data = self.cache.get(message.guild.id, {}).get(message.channel.id)
        if not data or not data["is_active"]:
            return

        now = time.time()
        if now - data["last_sent"] < data["cooldown_seconds"]:
            return

        if data.get("last_message_id"):
            with contextlib.suppress(discord.HTTPException):
                old_msg = await message.channel.fetch_message(data["last_message_id"])
                await old_msg.delete()

        new_msg = await message.channel.send(data["content"])

        data["last_message_id"] = new_msg.id
        data["last_sent"] = now


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Sticky(bot))
