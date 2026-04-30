from __future__ import annotations

from typing import Any

import discord
from discord import app_commands
from discord.ext import commands

from src.config.env import OWNER_IDS


def require_owner() -> Any:
    async def prefix_predicate(ctx: commands.Context) -> bool:
        if ctx.author.id not in OWNER_IDS:
            raise commands.NotOwner()
        return True

    async def slash_predicate(interaction: discord.Interaction) -> bool:
        if interaction.user.id not in OWNER_IDS:
            raise app_commands.CheckFailure("Owner only.")
        return True

    def decorator(func: Any) -> Any:
        wrapped = commands.check(prefix_predicate)(func)
        wrapped = app_commands.check(slash_predicate)(wrapped)
        return wrapped

    return decorator
