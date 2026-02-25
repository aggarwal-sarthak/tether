from collections import defaultdict

from discord.ext import commands

from src.config.env import INVITE_URL, OWNER_IDS, SUPPORT_SERVER_URL, VOTE_URL
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Help(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _resolve_command(self, name: str) -> commands.Command | None:
        query = name.lower().strip()

        for command in self.bot.walk_commands():
            if not command.parent:
                continue

            parent = command.parent

            if query == f"{parent.name} {command.name}":
                return command

            for alias in command.aliases:
                if query == f"{parent.name} {alias}":
                    return command

            for parent_alias in parent.aliases:
                if query == f"{parent_alias} {command.name}":
                    return command

        for command in self.bot.commands:
            if command.name == query:
                return command

            if query in command.aliases:
                return command

        return None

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
            if command.hidden:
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

        embed.add_field(
            name="🔗 Invite",
            value=f"[Add the bot]({INVITE_URL})",
            inline=True,
        )
        embed.add_field(
            name="🛠️ Support",
            value=f"[Get help]({SUPPORT_SERVER_URL})",
            inline=True,
        )
        embed.add_field(
            name="⬆️ Vote",
            value=f"[Vote now]({VOTE_URL})",
            inline=True,
        )

        return embed

    def _build_group_embed(
        self,
        ctx: commands.Context,
        command: commands.Command,
    ):
        embed = request_embed(
            ctx=ctx,
            title=f"Help . {command.qualified_name}",
            description=command.help or command.description or "No description provided.",
        )

        usage = f"{ctx.clean_prefix}{command.qualified_name} <subcommand>"
        embed.add_field(
            name="Usage",
            value=f"`{usage}`",
            inline=False,
        )

        subcommands = sorted(command.commands, key=lambda c: c.name)
        embed.add_field(
            name="Subcommands",
            value=", ".join(f"`{c.name}`" for c in subcommands),
            inline=False,
        )

        if command.aliases:
            embed.add_field(
                name="Aliases",
                value=", ".join(f"`{a}`" for a in command.aliases),
                inline=False,
            )

        return embed

    def _build_command_embed(
        self,
        ctx: commands.Context,
        command: commands.Command,
    ):
        embed = request_embed(
            ctx=ctx,
            title=f"Help . {command.qualified_name}",
            description=command.help or command.description or "No description provided.",
        )

        if command.aliases:
            embed.add_field(
                name="Aliases",
                value=", ".join(f"`{a}`" for a in command.aliases),
                inline=False,
            )

        usage = f"{ctx.clean_prefix}{command.qualified_name}"
        if command.signature:
            usage += f" {command.signature}"

        embed.add_field(
            name="Usage",
            value=f"`{usage}`",
            inline=False,
        )

        cooldown = getattr(command.callback, "__tether_cooldown__", None)
        if cooldown:
            embed.add_field(
                name="Cooldown",
                value=f"{cooldown['rate']} use(s) per {cooldown['per']}s",
                inline=False,
            )

        perms = getattr(command.callback, "__tether_permissions__", None)
        if perms:
            author_perms = [name.replace("_", " ") for name, required in perms["author"].items() if required]
            bot_perms = [name.replace("_", " ") for name, required in perms["bot"].items() if required]

            if author_perms:
                embed.add_field(
                    name="User Permissions",
                    value=", ".join(f"`{p}`" for p in author_perms),
                    inline=False,
                )

            if bot_perms:
                embed.add_field(
                    name="Bot Permissions",
                    value=", ".join(f"`{p}`" for p in bot_perms),
                    inline=False,
                )

        return embed

    @commands.hybrid_command(
        name="help",
        aliases=["commands", "cmds"],
        description="Show available commands or detailed help for a command",
        ignore_extra=False,
    )
    @require_permissions(guild_only=False)
    @hybrid_cooldown(1, 5)
    async def help(
        self,
        ctx: commands.Context,
        *,
        command_name: str | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if not command_name:
            embed = self._build_help_embed(
                ctx=ctx,
                is_developer=ctx.author.id in OWNER_IDS,
            )
            await send_msg(ctx, embed=embed)
            return

        command = self._resolve_command(command_name)
        if not command:
            await send_msg(ctx, content=f"No command named `{command_name}` found.")
            return

        if isinstance(command, commands.GroupMixin) and command.commands:
            embed = self._build_group_embed(ctx, command)
        else:
            embed = self._build_command_embed(ctx, command)

        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Help(bot))
