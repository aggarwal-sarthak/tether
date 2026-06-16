from discord.ext import commands

from src.config.env import OWNER_IDS
from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.help_menu import HelpMenuView, _collect_categories, _overview_embed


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

    def _build_group_embed(self, ctx: commands.Context, command: commands.Command):
        embed = request_embed(
            ctx=ctx,
            title=f"Help - {command.qualified_name}",
            description=command.help or command.description or "No description provided.",
        )

        usage = f"{ctx.clean_prefix}{command.qualified_name} <subcommand>"
        embed.add_field(name="Usage", value=f"`{usage}`", inline=False)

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

    def _build_command_embed(self, ctx: commands.Context, command: commands.Command):
        embed = request_embed(
            ctx=ctx,
            title=f"Help - {command.qualified_name}",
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

        embed.add_field(name="Usage", value=f"`{usage}`", inline=False)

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
        await defer_interaction(ctx)

        is_developer = ctx.author.id in OWNER_IDS

        if not command_name:
            categories = _collect_categories(self.bot, is_developer=is_developer)
            embed = _overview_embed(ctx, self.bot, categories)
            view = HelpMenuView(ctx, self.bot, categories, ctx.author.id)
            msg = await send_msg(ctx, embed=embed, view=view)
            if msg is not None:
                view.message = msg
            elif ctx.interaction:
                view.message = await ctx.interaction.original_response()
            return

        command = self._resolve_command(command_name)
        if not command:
            embed = request_embed(
                ctx=ctx,
                title="Command Not Found",
                description=f"{MESSAGE_EMOJIS.failed} No command named `{command_name}` exists.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        if isinstance(command, commands.GroupMixin) and command.commands:
            embed = self._build_group_embed(ctx, command)
        else:
            embed = self._build_command_embed(ctx, command)

        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Help(bot))
