from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_PROTECTED_COMMANDS = {
    "enable",
    "disable",
}


class Commands(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="disable",
        description="Disable a command in this server",
        ignore_extra=False,
    )
    @require_permissions(author=["administrator"])
    @hybrid_cooldown(1, 10)
    async def disable(
        self,
        ctx: commands.Context,
        command_name: str,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        command = self.bot.get_command(command_name)
        if command is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Command",
                description=f"{MESSAGE_EMOJIS.failed} That command does not exist.",
            )
            await send_msg(ctx, embed=embed)
            return

        qualified = command.qualified_name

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

        await self.bot.guild_commands.disable(
            ctx.guild.id,
            qualified,
        )

        embed = request_embed(
            ctx=ctx,
            title="Command Disabled",
            description=f"{MESSAGE_EMOJIS.success} `{qualified}` has been disabled in this server.",
        )

        await send_msg(ctx, embed=embed)

    @commands.hybrid_command(
        name="enable",
        description="Enable a command in this server",
    )
    @require_permissions(author=["administrator"])
    @hybrid_cooldown(1, 10)
    async def enable(
        self,
        ctx: commands.Context,
        command_name: str,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        command = self.bot.get_command(command_name)
        if command is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Command",
                description=f"{MESSAGE_EMOJIS.failed} That command does not exist.",
            )
            await send_msg(ctx, embed=embed)
            return

        qualified = command.qualified_name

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

        await self.bot.guild_commands.enable(
            ctx.guild.id,
            qualified,
        )

        embed = request_embed(
            ctx=ctx,
            title="Command Enabled",
            description=f"{MESSAGE_EMOJIS.success} `{qualified}` has been enabled in this server.",
        )

        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Commands(bot))
