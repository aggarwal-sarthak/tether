from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

import discord

if TYPE_CHECKING:
    from src.core.bot import Tether


async def get_or_fetch_user(bot: "Tether", user_id: int) -> discord.User | None:
    user = bot.get_user(user_id)
    if user is None:
        with contextlib.suppress(discord.NotFound):
            user = await bot.fetch_user(user_id)
    return user
