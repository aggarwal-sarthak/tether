from __future__ import annotations

import contextlib
import time
from typing import Any

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

MAX_STICKIES_PER_GUILD = 5


class StickyCreateModal(discord.ui.Modal, title="Create Sticky Message"):
    content = discord.ui.TextInput(
        label="Sticky Content",
        style=discord.TextStyle.paragraph,
        max_length=2000,
    )

    def __init__(self, cog: Sticky) -> None:
        super().__init__()
        self.cog = cog

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return

        success = await self.cog._set_sticky(
            guild_id=interaction.guild.id,
            channel_id=interaction.channel.id,
            content=self.content.value,
        )

        if not success:
            embed = request_embed(
                interaction,
                title="Sticky Limit Reached",
                description=f"Maximum of {MAX_STICKIES_PER_GUILD} sticky channels per server.",
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = request_embed(
            interaction,
            title="Sticky Created",
            description="Sticky message has been set for this channel.",
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class Sticky(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.guilds = bot.mongo.collection("guilds")
        self.cache: dict[int, dict[int, dict[str, Any]]] = {}

    async def cog_load(self) -> None:
        await self._load_stickies()

    async def _load_stickies(self) -> None:
        async for guild_doc in self.guilds.find({"stickies": {"$exists": True}}):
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

        await self.guilds.update_one(
            {"_id": guild_id},
            {"$set": {f"stickies.{channel_id}": sticky_data}},
            upsert=True,
        )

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

        await self.guilds.update_one(
            {"_id": guild_id},
            {"$set": {f"stickies.{channel_id}.is_active": active}},
        )

        return True

    async def _remove_sticky(
        self,
        guild_id: int,
        channel_id: int,
    ) -> None:
        self.cache.get(guild_id, {}).pop(channel_id, None)

        await self.guilds.update_one(
            {"_id": guild_id},
            {"$unset": {f"stickies.{channel_id}": ""}},
        )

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
            await ctx.interaction.response.send_modal(StickyCreateModal(self))
            return

        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if content is None:
            embed = request_embed(
                ctx=ctx,
                title="Missing Content",
                description="Provide sticky content.",
            )
            await send_msg(ctx, embed=embed)
            return

        success = await self._set_sticky(
            guild_id=ctx.guild.id,
            channel_id=ctx.channel.id,
            content=content,
        )

        if not success:
            embed = request_embed(
                ctx=ctx,
                title="Sticky Limit Reached",
                description=f"Maximum of {MAX_STICKIES_PER_GUILD} sticky channels per server.",
            )
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="Sticky Created")
        await send_msg(ctx, embed=embed)

    @sticky.command(name="pause")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 5)
    async def pause(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        success = await self._set_active(
            ctx.guild.id,
            ctx.channel.id,
            False,
        )

        if not success:
            embed = request_embed(ctx=ctx, title="No Sticky Found")
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="Sticky Paused")
        await send_msg(ctx, embed=embed)

    @sticky.command(name="resume")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 5)
    async def resume(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        success = await self._set_active(
            ctx.guild.id,
            ctx.channel.id,
            True,
        )

        if not success:
            embed = request_embed(ctx=ctx, title="No Sticky Found")
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="Sticky Resumed")
        await send_msg(ctx, embed=embed)

    @sticky.command(name="remove")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 5)
    async def remove(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        guild_id = ctx.guild.id
        channel_id = ctx.channel.id

        data = self.cache.get(guild_id, {}).get(channel_id)

        if not data:
            embed = request_embed(ctx=ctx, title="No Sticky Found")
            await send_msg(ctx, embed=embed)
            return

        if data.get("last_message_id"):
            with contextlib.suppress(discord.HTTPException):
                msg = await ctx.channel.fetch_message(data["last_message_id"])
                await msg.delete()

        await self._remove_sticky(guild_id, channel_id)

        embed = request_embed(ctx=ctx, title="Sticky Removed")
        await send_msg(ctx, embed=embed)

    @sticky.command(name="list")
    @require_permissions(author=["manage_messages"])
    @hybrid_cooldown(1, 5)
    async def list(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        guild_cache = self.cache.get(ctx.guild.id)

        if not guild_cache:
            embed = request_embed(ctx=ctx, title="No Stickies Found")
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(ctx=ctx, title="Sticky Messages")

        for channel_id, data in guild_cache.items():
            channel = ctx.guild.get_channel(channel_id)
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
