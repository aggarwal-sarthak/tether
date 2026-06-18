import discord
from discord import Color
from discord.ext import commands

from src.core.embed.base import base_embed


def request_embed(
    ctx: commands.Context | discord.Interaction,
    *,
    title: str | None = None,
    description: str | None = None,
    color: Color | int | None = None,
) -> discord.Embed:
    embed = base_embed(title=title, description=description, color=color)
    user = ctx.author if isinstance(ctx, commands.Context) else ctx.user
    embed.set_footer(
        text=f"Requested by {user}",
        icon_url=user.display_avatar.url,
    )
    return embed
