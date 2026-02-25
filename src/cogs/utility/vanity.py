from __future__ import annotations

import discord
from discord.ext import commands

from src.core.checks.permissions import require_permissions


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
            await ctx.send("This command can only be used in a server.")
            return

        try:
            invite = await ctx.guild.vanity_invite()
        except discord.Forbidden:
            await ctx.send("I do not have permission to fetch the vanity URL.")
            return
        except discord.HTTPException:
            await ctx.send("Failed to fetch the vanity URL.")
            return

        if invite is None:
            await ctx.send("This server does not have a vanity URL.")
            return

        await ctx.send(invite.url)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Vanity(bot))
