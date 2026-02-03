from collections import defaultdict

from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Help(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _build_help_embed(
        self,
        ctx: commands.Context,
        *,
        is_developer: bool,
    ):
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

        embed = request_embed(
            ctx=ctx,
            title="Help Menu",
            description="Available commands grouped by category.",
        )

        if self.bot.user and self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        for category in sorted(categories):
            embed.add_field(
                name=category.replace("_", " ").title(),
                value=", ".join(sorted(categories[category])),
                inline=False,
            )

        return embed

    @commands.hybrid_command(
        name="help",
        aliases=["commands", "cmds"],
        description="Show available commands",
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def help(
        self,
        ctx: commands.Context,
    ) -> None:
        embed = self._build_help_embed(
            ctx=ctx,
            is_developer=ctx.author.id in OWNER_IDS,
        )

        await send_msg(
            ctx,
            embed=embed,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Help(bot))
