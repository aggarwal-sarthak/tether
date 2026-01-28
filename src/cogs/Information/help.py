from collections import defaultdict

import discord
from discord import app_commands
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.constants.colors import EMBED_COLOR


class Help(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _build_help_embed(self, *, is_developer: bool) -> discord.Embed:
        categories: dict[str, list[str]] = defaultdict(list)

        for command in self.bot.walk_commands():
            if command.cog is None:
                continue

            module = command.cog.__module__
            parts = module.split(".")
            category = parts[2] if len(parts) >= 3 else "other"

            if category == "developer" and not is_developer:
                continue

            categories[category].append(f"`{command.qualified_name}`")

        embed = discord.Embed(
            title="Help Menu",
            color=EMBED_COLOR,
        )

        if self.bot.user and self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        for category in sorted(categories):
            cmds = ", ".join(sorted(categories[category]))
            embed.add_field(
                name=category.title(),
                value=cmds,
                inline=False,
            )

        return embed

    @commands.command(name="help", help="Show available commands")
    async def help(self, ctx: commands.Context) -> None:
        is_dev = ctx.author.id in OWNER_IDS
        embed = self._build_help_embed(is_developer=is_dev)
        await ctx.send(embed=embed)

    @app_commands.command(name="help", description="Show available commands")
    async def help_slash(self, interaction: discord.Interaction) -> None:
        is_dev = interaction.user.id in OWNER_IDS
        embed = self._build_help_embed(is_developer=is_dev)
        await interaction.response.send_message(
            embed=embed,
            ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Help(bot))
