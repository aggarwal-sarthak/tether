from __future__ import annotations

import asyncio
import platform

import discord
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.utils.users import get_or_fetch_user


class About(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="about",
        description="Information about the bot",
        ignore_extra=False,
    )
    @require_permissions(guild_only=False)
    @hybrid_cooldown(1, 5)
    async def about(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        fetched = await asyncio.gather(*(get_or_fetch_user(self.bot, oid) for oid in OWNER_IDS))
        owners = [u.mention for u in fetched if u is not None]

        bot_user = self.bot.user

        embed = request_embed(
            ctx=ctx,
            title="About",
            description="General information and identity of the bot.",
        )

        if bot_user:
            embed.add_field(
                name="Bot",
                value=f"Name: `{bot_user}`\nID: `{bot_user.id}`",
                inline=False,
            )

        embed.add_field(
            name="Owners",
            value=", ".join(owners) if owners else "Unknown",
            inline=False,
        )

        embed.add_field(
            name="Technology",
            value=(f"Python `{platform.python_version()}`\ndiscord.py `{discord.__version__}`"),
            inline=True,
        )

        embed.add_field(
            name="Platform",
            value=platform.system(),
            inline=True,
        )

        if bot_user:
            embed.set_thumbnail(url=bot_user.display_avatar.url)

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(About(bot))
