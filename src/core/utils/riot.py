from __future__ import annotations

from typing import TYPE_CHECKING

from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from discord.ext import commands


def parse_riot_id(riot: str) -> tuple[str, str] | None:
    if not riot:
        return None

    riot = riot.strip()

    if "#" not in riot:
        return None

    name, tag = riot.split("#", 1)

    name = name.strip()
    tag = tag.strip()

    if not name or not tag:
        return None

    return name, tag


async def resolve_riot_id(
    ctx: commands.Context,
    riot: str,
) -> tuple[str, str] | None:
    parsed = parse_riot_id(riot)

    if parsed is not None:
        return parsed

    embed = request_embed(
        ctx=ctx,
        title="Invalid Riot ID",
        description="Use the format: `name#tag`",
    )

    await send_msg(
        ctx,
        embed=embed,
        ephemeral=ctx.interaction is not None,
    )

    return None
