from typing import Any

import discord
from discord import app_commands
from discord.ext import commands


def require_hierarchy(param: str) -> Any:
    async def predicate(ctx_or_interaction) -> bool:
        if isinstance(ctx_or_interaction, commands.Context):
            guild = ctx_or_interaction.guild
            author = ctx_or_interaction.author
            target = ctx_or_interaction.kwargs.get(param)
        else:
            guild = ctx_or_interaction.guild
            author = ctx_or_interaction.user
            target = ctx_or_interaction.namespace.__dict__.get(param)

        if guild is None:
            raise commands.NoPrivateMessage()

        if not isinstance(target, discord.Member):
            return True

        if target.id == guild.owner_id:
            raise commands.CheckFailure("You cannot act on the guild owner.")

        if target.id == author.id:
            raise commands.CheckFailure("You cannot target yourself.")

        if target.top_role >= author.top_role:
            raise commands.CheckFailure("Target has equal or higher role than you.")

        bot_member = guild.me
        if bot_member and target.top_role >= bot_member.top_role:
            raise commands.CheckFailure("Target has equal or higher role than the bot.")

        return True

    def decorator(func):
        wrapped = commands.check(predicate)(func)
        wrapped = app_commands.check(predicate)(wrapped)
        return wrapped

    return decorator
