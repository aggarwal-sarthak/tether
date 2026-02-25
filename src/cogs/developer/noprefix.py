from __future__ import annotations

from typing import Set

import discord
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class NoPrefix(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        if not hasattr(self.bot, "global_noprefix_users"):
            self.bot.global_noprefix_users: Set[int] = set()

    async def cog_load(self) -> None:
        await self._load_cache()

    async def _load_cache(self) -> None:
        collection = self.bot.mongo.collection("users")

        self.bot.global_noprefix_users.clear()

        async for doc in collection.find({"no_prefix": True}):
            self.bot.global_noprefix_users.add(doc["_id"])

    def _is_owner(self, user_id: int) -> bool:
        return user_id in OWNER_IDS

    @commands.hybrid_group(
        name="noprefix",
        aliases=["np"],
        description="Manage global noprefix users (developer only)",
        invoke_without_command=True,
        ignore_extra=False,
    )
    async def noprefix(self, ctx: commands.Context) -> None:
        if not self._is_owner(ctx.author.id):
            embed = request_embed(
                ctx=ctx,
                title="Access Denied",
                description="You are not authorized to use this command.",
            )
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(
            ctx=ctx,
            title="NoPrefix Usage",
            description="Use `noprefix add <user>` or `noprefix remove <user>`",
        )
        await send_msg(ctx, embed=embed)

    @noprefix.command(name="add", aliases=["enable", "a"])
    async def noprefix_add(
        self,
        ctx: commands.Context,
        user: discord.User,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if not self._is_owner(ctx.author.id):
            embed = request_embed(
                ctx=ctx,
                title="Access Denied",
                description="You are not authorized to use this command.",
            )
            await send_msg(ctx, embed=embed)
            return

        if user.id in self.bot.global_noprefix_users:
            embed = request_embed(
                ctx=ctx,
                title="Already Enabled",
                description=f"{user.mention} already has global noprefix.",
            )
            await send_msg(ctx, embed=embed)
            return

        collection = self.bot.mongo.collection("users")

        await collection.update_one(
            {"_id": user.id},
            {"$set": {"no_prefix": True}},
            upsert=True,
        )

        self.bot.global_noprefix_users.add(user.id)

        embed = request_embed(
            ctx=ctx,
            title="NoPrefix Granted",
            description=f"{user.mention} now has global noprefix access.",
        )
        await send_msg(ctx, embed=embed)

    @noprefix.command(name="remove", aliases=["rm", "r"])
    async def noprefix_remove(
        self,
        ctx: commands.Context,
        user: discord.User,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if not self._is_owner(ctx.author.id):
            embed = request_embed(
                ctx=ctx,
                title="Access Denied",
                description="You are not authorized to use this command.",
            )
            await send_msg(ctx, embed=embed)
            return

        if user.id not in self.bot.global_noprefix_users:
            embed = request_embed(
                ctx=ctx,
                title="Not Enabled",
                description=f"{user.mention} does not have global noprefix.",
            )
            await send_msg(ctx, embed=embed)
            return

        collection = self.bot.mongo.collection("users")

        await collection.update_one(
            {"_id": user.id},
            {"$set": {"no_prefix": False}},
        )

        self.bot.global_noprefix_users.discard(user.id)

        embed = request_embed(
            ctx=ctx,
            title="NoPrefix Removed",
            description=f"{user.mention} no longer has global noprefix access.",
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(NoPrefix(bot))
