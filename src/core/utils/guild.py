from __future__ import annotations

import discord


async def fetch_guild_owner(
    bot: discord.Client,
    guild: discord.Guild,
) -> discord.Member | discord.User | None:
    """Return the guild owner as a Member if cached, falling back to a User fetch.

    Returns None if the owner cannot be resolved.
    """
    owner = guild.owner
    if owner is not None:
        return owner

    try:
        return await guild.fetch_member(guild.owner_id)
    except discord.HTTPException:
        pass

    try:
        return await bot.fetch_user(guild.owner_id)
    except discord.HTTPException:
        return None
