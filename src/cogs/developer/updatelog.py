from __future__ import annotations

import discord
from discord.ext import commands

from src.core.checks.owner import require_owner
from src.core.embed.factory import request_embed
from src.core.storage.updatelog import clear_active_updatelog, get_active_updatelog
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.updatelog_creator import UpdatelogCreator


class Updatelog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="updatelog",
        invoke_without_command=True,
        description="Manage the bot update log",
        ignore_extra=False,
    )
    @require_owner()
    async def updatelog(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Updatelog Commands",
            description=(
                "`updatelog post` - Create or replace the active updatelog\n"
                "`updatelog clear` - Remove the active updatelog\n"
                "`updatelog status` - Show the current active updatelog"
            ),
        )
        await send_msg(ctx, embed=embed, ephemeral=True)

    @updatelog.command(
        name="post",
        description="Create or replace the active updatelog",
    )
    @require_owner()
    async def post(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx, ephemeral=True)

        view = UpdatelogCreator(author_id=ctx.author.id, ctx=ctx)
        await send_msg(ctx, embed=view.embed, view=view, ephemeral=True)
        if ctx.interaction:
            view.message = await ctx.interaction.original_response()

    @updatelog.command(
        name="clear",
        description="Remove the active updatelog",
    )
    @require_owner()
    async def clear(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx, ephemeral=True)

        doc = await get_active_updatelog(self.bot)
        if doc is None:
            embed = request_embed(
                ctx=ctx,
                title="No Active Updatelog",
                description="There is no active updatelog to clear.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        await clear_active_updatelog(self.bot)
        embed = request_embed(
            ctx=ctx,
            title="Updatelog Cleared",
            description="Active updatelog removed. No further notifications will be sent.",
        )
        await send_msg(ctx, embed=embed, ephemeral=True)

    @updatelog.command(
        name="status",
        description="Show the current active updatelog",
    )
    @require_owner()
    async def status(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx, ephemeral=True)

        doc = await get_active_updatelog(self.bot)
        if doc is None:
            embed = request_embed(
                ctx=ctx,
                title="No Active Updatelog",
                description="No updatelog is currently active.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        seen: list[int] = doc.get("seen_guilds", [])
        updatelog_embed = discord.Embed.from_dict(doc["embed_data"])
        updatelog_embed.set_footer(text=f"Seen by {len(seen)} guild(s)")
        await send_msg(ctx, embed=updatelog_embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Updatelog(bot))
