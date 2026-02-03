from discord.ext import commands

from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Commands(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="command",
        invoke_without_command=True,
        aliases=["cmd"],
        description="Enable or disable commands in this server",
    )
    @commands.has_permissions(administrator=True)
    @commands.bot_has_permissions(send_messages=True)
    async def command(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Command Management",
        )
        embed.add_field(
            name="Disable Command",
            value="`command disable <command>`",
            inline=False,
        )
        embed.add_field(
            name="Enable Command",
            value="`command enable <command>`",
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
        )

    @command.command(
        name="disable",
        description="Disable a command in this server",
    )
    @commands.has_permissions(administrator=True)
    @commands.bot_has_permissions(send_messages=True)
    @commands.cooldown(
        rate=1,
        per=10,
        type=commands.BucketType.guild,
    )
    async def disable(
        self,
        ctx: commands.Context,
        command_name: str,
    ) -> None:
        if ctx.guild is None:
            return

        command = self.bot.get_command(command_name)
        if command is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Command",
                description="That command does not exist.",
            )
            await send_msg(ctx, embed=embed)
            return

        qualified = command.qualified_name

        await self.bot.guild_commands.disable(
            ctx.guild.id,
            qualified,
        )

        embed = request_embed(
            ctx=ctx,
            title="Command Disabled",
            description=f"`{qualified}` has been disabled in this server.",
        )

        await send_msg(
            ctx,
            embed=embed,
        )

    @command.command(
        name="enable",
        description="Enable a command in this server",
    )
    @commands.has_permissions(administrator=True)
    @commands.bot_has_permissions(send_messages=True)
    @commands.cooldown(
        rate=1,
        per=10,
        type=commands.BucketType.guild,
    )
    async def enable(
        self,
        ctx: commands.Context,
        command_name: str,
    ) -> None:
        if ctx.guild is None:
            return

        command = self.bot.get_command(command_name)
        if command is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Command",
                description="That command does not exist.",
            )
            await send_msg(ctx, embed=embed)
            return

        qualified = command.qualified_name

        await self.bot.guild_commands.enable(
            ctx.guild.id,
            qualified,
        )

        embed = request_embed(
            ctx=ctx,
            title="Command Enabled",
            description=f"`{qualified}` has been enabled in this server.",
        )

        await send_msg(
            ctx,
            embed=embed,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Commands(bot))
