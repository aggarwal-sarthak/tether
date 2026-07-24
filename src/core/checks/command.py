from discord.ext import commands

from src.core.storage.commands import command_category


async def guild_command_gate(ctx: commands.Context) -> bool:
    if ctx.command is None:
        return True

    guild_id = ctx.guild.id if ctx.guild else None
    category = command_category(ctx.command)

    if not await ctx.bot.guild_commands.is_category_enabled(guild_id, category):
        return False

    return await ctx.bot.guild_commands.is_enabled(guild_id, ctx.command.qualified_name)
