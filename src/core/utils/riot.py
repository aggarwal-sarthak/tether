from __future__ import annotations

from typing import TYPE_CHECKING, Any

import discord
from discord.ext import commands

from src.core.embed.factory import request_embed
from src.core.storage.users import get_user_valorant
from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from src.core.bot import Tether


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


async def resolve_valorant_account(
    ctx: commands.Context,
    bot: "Tether",
    riot: str | None,
) -> dict[str, Any] | None:
    """Resolve a Valorant account from a Riot ID string or the author's linked account.

    Returns the raw Henrik account response dict on success, or None if the
    account could not be resolved (an error embed is sent automatically).
    """
    if not riot:
        valorant = await get_user_valorant(bot, ctx.author.id)
        if not valorant or not valorant.get("puuid"):
            embed = request_embed(
                ctx=ctx,
                title="No Account Linked",
                description="You have not linked a Valorant account. Please provide a Riot ID or use `vaccount set` to link your account.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return None
        account = await bot.henrik.get_account_by_puuid(valorant["puuid"])
    else:
        parsed = await resolve_riot_id(ctx, riot)
        if parsed is None:
            return None
        riot_name, riot_tag = parsed
        account = await bot.henrik.get_account(riot_name, riot_tag)

    if account is None or account.get("data") is None:
        embed = request_embed(
            ctx=ctx,
            title="Account Not Found",
            description="The account does not exist or the profile is private.",
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
        return None

    return account
