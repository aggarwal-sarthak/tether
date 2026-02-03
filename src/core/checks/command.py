from discord.ext import commands


async def guild_command_gate(ctx: commands.Context) -> bool:
    if ctx.command is None:
        return True

    return await ctx.bot.guild_commands.is_enabled(
        ctx.guild.id if ctx.guild else None,
        ctx.command.qualified_name,
    )
