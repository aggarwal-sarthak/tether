from __future__ import annotations

from typing import Any

import discord
from discord import app_commands
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.storage.votes import has_active_vote


class VoteRequired(commands.CheckFailure):
    pass


def require_vote() -> Any:
    async def predicate(ctx: commands.Context | discord.Interaction) -> bool:
        if isinstance(ctx, commands.Context):
            user_id = ctx.author.id
            bot = ctx.bot
        else:
            user_id = ctx.user.id
            bot = ctx.client

        if user_id in OWNER_IDS:
            return True

        if await has_active_vote(bot, user_id):
            return True

        raise VoteRequired()

    def decorator(func: Any) -> Any:
        wrapped = commands.check(predicate)(func)
        wrapped = app_commands.check(predicate)(wrapped)
        return wrapped

    return decorator
