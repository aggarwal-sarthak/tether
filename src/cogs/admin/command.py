from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.storage.audit import record_audit
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_PROTECTED_COMMANDS = {
    "command enable",
    "command disable",
}


class Commands(commands.Cog):

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="command",
        invoke_without_command=True,
        description="Enable or disable commands in this server",
        ignore_extra=False,
    )
    @require_permissions(author=["administrator"])
    async def command(self, ctx: commands.Context) -> None:
        embed = request_embed(ctx=ctx, title="Command Management")
        embed.add_field(name="Disable", value="`command disable <name>`", inline=False)
        embed.add_field(name="Enable", value="`command enable <name>`", inline=False)
        await send_msg(ctx, embed=embed)

    @command.command(name="disable", description="Disable a command in this server")
    @require_permissions(author=["administrator"])
    @hybrid_cooldown(1, 10)
    async def command_disable(
        self,
        ctx: commands.Context,
        command_name: str,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        cmd = self.bot.get_command(command_name)
        if cmd is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Command",
                description=f"{MESSAGE_EMOJIS.failed} That command does not exist.",
            )
            await send_msg(ctx, embed=embed)
            return

        qualified = cmd.qualified_name

        if qualified in _PROTECTED_COMMANDS:
            embed = request_embed(
                ctx=ctx,
                title="Protected Command",
                description=f"{MESSAGE_EMOJIS.failed} This command cannot be disabled.",
            )
            await send_msg(ctx, embed=embed)
            return

        is_enabled = await self.bot.guild_commands.is_enabled(ctx.guild.id, qualified)
        if not is_enabled:
            embed = request_embed(
                ctx=ctx,
                title="Already Disabled",
                description=f"{MESSAGE_EMOJIS.warning} `{qualified}` is already disabled in this server.",
            )
            await send_msg(ctx, embed=embed)
            return

        await self.bot.guild_commands.disable(ctx.guild.id, qualified)
        await record_audit(
            self.bot,
            ctx.guild.id,
            setting="modules",
            action="disabled",
            detail=f"/{qualified}",
            actor_id=ctx.author.id,
            actor_name=ctx.author.name,
            source="discord",
        )

        embed = request_embed(
            ctx=ctx,
            title="Command Disabled",
            description=f"{MESSAGE_EMOJIS.success} `{qualified}` has been disabled in this server.",
        )
        await send_msg(ctx, embed=embed)

    @command.command(name="enable", description="Enable a command in this server")
    @require_permissions(author=["administrator"])
    @hybrid_cooldown(1, 10)
    async def command_enable(
        self,
        ctx: commands.Context,
        command_name: str,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        cmd = self.bot.get_command(command_name)
        if cmd is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Command",
                description=f"{MESSAGE_EMOJIS.failed} That command does not exist.",
            )
            await send_msg(ctx, embed=embed)
            return

        qualified = cmd.qualified_name

        if qualified in _PROTECTED_COMMANDS:
            embed = request_embed(
                ctx=ctx,
                title="Protected Command",
                description=f"{MESSAGE_EMOJIS.failed} This command is always enabled.",
            )
            await send_msg(ctx, embed=embed)
            return

        is_enabled = await self.bot.guild_commands.is_enabled(ctx.guild.id, qualified)
        if is_enabled:
            embed = request_embed(
                ctx=ctx,
                title="Already Enabled",
                description=f"{MESSAGE_EMOJIS.warning} `{qualified}` is already enabled in this server.",
            )
            await send_msg(ctx, embed=embed)
            return

        await self.bot.guild_commands.enable(ctx.guild.id, qualified)
        await record_audit(
            self.bot,
            ctx.guild.id,
            setting="modules",
            action="enabled",
            detail=f"/{qualified}",
            actor_id=ctx.author.id,
            actor_name=ctx.author.name,
            source="discord",
        )

        embed = request_embed(
            ctx=ctx,
            title="Command Enabled",
            description=f"{MESSAGE_EMOJIS.success} `{qualified}` has been enabled in this server.",
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Commands(bot))
