from __future__ import annotations

import discord
from discord.ext import commands

from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Vanity(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vanity",
        description="Returns the server vanity URL.",
        ignore_extra=False,
    )
    @require_permissions()
    async def vanity(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            await send_msg(
                ctx,
                embed=request_embed(ctx=ctx, title="Server Only", description="This command can only be used in a server."),
                ephemeral=True,
            )
            return

        try:
            invite = await ctx.guild.vanity_invite()
        except discord.Forbidden:
            await send_msg(
                ctx,
                embed=request_embed(ctx=ctx, title="Missing Permissions", description="I do not have permission to fetch the vanity URL."),
                ephemeral=ctx.interaction is not None,
            )
            return
        except discord.HTTPException:
            await send_msg(
                ctx,
                embed=request_embed(ctx=ctx, title="Fetch Failed", description="Failed to fetch the vanity URL."),
                ephemeral=ctx.interaction is not None,
            )
            return

        if invite is None:
            await send_msg(
                ctx,
                embed=request_embed(ctx=ctx, title="No Vanity URL", description="This server does not have a vanity URL."),
                ephemeral=ctx.interaction is not None,
            )
            return

        await send_msg(
            ctx,
            embed=request_embed(ctx=ctx, title="Vanity URL", description=invite.url),
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Vanity(bot))
