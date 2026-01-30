from collections import defaultdict

import discord
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.constants.colors import EMBED_COLOR


class Help(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _respond(
        self,
        ctx: commands.Context,
        embed: discord.Embed,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.send_message(
                embed=embed,
                ephemeral=True,
            )
        else:
            await ctx.send(embed=embed)

    def _build_help_embed(
        self,
        *,
        is_developer: bool,
    ) -> discord.Embed:
        categories: dict[str, list[str]] = defaultdict(list)
        seen: set[str] = set()

        for command in self.bot.walk_commands():
            if command.cog is None:
                continue

            if command.parent is not None:
                continue

            name = command.name
            if name in seen:
                continue
            seen.add(name)

            module = command.cog.__module__
            parts = module.split(".")
            category = parts[2] if len(parts) >= 3 else "other"

            if category == "developer" and not is_developer:
                continue

            categories[category].append(f"`{name}`")

        embed = discord.Embed(
            title="Help Menu",
            description="Available commands grouped by category.",
            color=EMBED_COLOR,
        )

        if self.bot.user and self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        for category in sorted(categories):
            embed.add_field(
                name=category.replace("_", " ").title(),
                value="\n".join(sorted(categories[category])),
                inline=False,
            )

        footer_parts = ["Use slash or prefix commands"]
        if is_developer:
            footer_parts.append("Developer commands visible")

        embed.set_footer(text=" • ".join(footer_parts))

        return embed

    @commands.hybrid_command(
        name="help",
        aliases=["commands", "cmds"],
        description="Show available commands",
    )
    @commands.cooldown(
        rate=1,
        per=10,
        type=commands.BucketType.user,
    )
    @commands.bot_has_permissions(embed_links=True)
    @commands.has_permissions(send_messages=True)
    async def help(
        self,
        ctx: commands.Context,
    ) -> None:
        embed = self._build_help_embed(
            is_developer=ctx.author.id in OWNER_IDS,
        )
        await self._respond(ctx, embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Help(bot))
