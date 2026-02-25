import platform

import discord
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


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
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        owners: list[str] = []

        for owner_id in OWNER_IDS:
            user = self.bot.get_user(owner_id)
            if user is None:
                try:
                    user = await self.bot.fetch_user(owner_id)
                except discord.NotFound:
                    continue

            owners.append(user.mention)

        embed = request_embed(
            ctx=ctx,
            title="About",
            description="General information and identity of the bot.",
        )

        embed.add_field(
            name="Bot",
            value=(f"Name: `{self.bot.user}`\nID: `{self.bot.user.id}`"),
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

        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(About(bot))
