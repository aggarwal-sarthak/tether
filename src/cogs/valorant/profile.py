from __future__ import annotations

import asyncio
import re
from collections import defaultdict
from typing import TYPE_CHECKING

import discord
from discord.ext import commands

from src.constants.valorant_ranks import RANK
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import resolve_riot_id
from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from src.core.services.henrik import HenrikClient
    from src.core.services.valorant import ValorantAPIClient


TIER_ID_TO_EMOJI: dict[int, str] = {
    0: RANK.unranked,
    3: RANK.iron1,
    4: RANK.iron2,
    5: RANK.iron3,
    6: RANK.bronze1,
    7: RANK.bronze2,
    8: RANK.bronze3,
    9: RANK.silver1,
    10: RANK.silver2,
    11: RANK.silver3,
    12: RANK.gold1,
    13: RANK.gold2,
    14: RANK.gold3,
    15: RANK.platinum1,
    16: RANK.platinum2,
    17: RANK.platinum3,
    18: RANK.diamond1,
    19: RANK.diamond2,
    20: RANK.diamond3,
    21: RANK.ascendant1,
    22: RANK.ascendant2,
    23: RANK.ascendant3,
    24: RANK.immortal1,
    25: RANK.immortal2,
    26: RANK.immortal3,
    27: RANK.radiant,
}


def max_acts_for_episode(episode_num: int) -> int:
    return 3 if episode_num <= 9 else 6


def rank_emoji_from_tier(tier_id: int | None) -> str:
    if tier_id is None:
        return RANK.unranked
    return TIER_ID_TO_EMOJI.get(tier_id, RANK.unranked)


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color[:6]
    return (
        int(hex_color[0:2], 16),
        int(hex_color[2:4], 16),
        int(hex_color[4:6], 16),
    )


DIVISION_COLORS: dict[str, tuple[int, int, int]] = {
    "iron": _hex_to_rgb("4f514f"),
    "bronze": _hex_to_rgb("a5855d"),
    "silver": _hex_to_rgb("bbc2c2"),
    "gold": _hex_to_rgb("eccf56"),
    "platinum": _hex_to_rgb("59a9b6"),
    "diamond": _hex_to_rgb("b489c4"),
    "ascendant": _hex_to_rgb("6ae2af"),
    "immortal": _hex_to_rgb("bb3d65"),
    "radiant": _hex_to_rgb("ffffaa"),
}


def rank_color(rank: str) -> discord.Colour:
    r = rank.lower()
    for division, rgb in DIVISION_COLORS.items():
        if division in r:
            return discord.Colour.from_rgb(*rgb)
    return discord.Colour.from_rgb(255, 255, 255)


def rr_bar(current: int, total: int = 100, length: int = 20) -> str:
    current = max(0, min(current, total))
    filled = int((current / total) * length)
    return f"{'█' * filled}{'░' * (length - filled)} {current}/{total} RR"


class VProfile(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.users = self.bot.mongo.db["users"]

    @property
    def henrik(self) -> HenrikClient:
        return self.bot.henrik

    @property
    def valorant_api(self) -> ValorantAPIClient:
        return self.bot.valorant_api

    @commands.hybrid_command(
        name="vprofile",
        description="View a Valorant profile and rank",
        aliases=["vprof", "valorantprofile"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vprofile(
        self,
        ctx: commands.Context,
        riot: str | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(
                thinking=True,
                ephemeral=True,
            )

        if not riot:
            user = await self.users.find_one(
                {"_id": ctx.author.id},
                {"valorant": 1},
            )

            valorant = user.get("valorant") if user else None
            if not valorant or not valorant.get("puuid"):
                embed = request_embed(
                    ctx=ctx,
                    title="No Account Linked",
                    description="You have not linked a Valorant account. Please provide a Riot ID or use `vaccount set` to link your account.",
                )
                await send_msg(
                    ctx,
                    embed=embed,
                    ephemeral=ctx.interaction is not None,
                )
                return

            puuid = valorant.get("puuid")
            account = await self.henrik.get_account_by_puuid(puuid)
        else:
            parsed = await resolve_riot_id(ctx, riot)

            if parsed is None:
                return

            riot_name, riot_tag = parsed

            account = await self.henrik.get_account(riot_name, riot_tag)

        if account is None or account.get("data") is None:
            embed = request_embed(
                ctx=ctx,
                title="Account Not Found",
                description="The account does not exist or the profile is private.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        account_data = account["data"]

        region = account_data.get("region")
        account_level = account_data.get("account_level")
        name = account_data.get("name")
        tag = account_data.get("tag")

        platforms = account_data.get("platforms") or []
        if not platforms:
            embed = request_embed(
                ctx=ctx,
                title="No Platform Data",
                description="No platform information is available for this account.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        platform = platforms[0]

        card_task = self.valorant_api.get_card(account_data.get("card"), "wideArt")
        title_task = self.valorant_api.get_title(account_data.get("title"))
        mmr_task = self.henrik.get_mmr(region, platform, name, tag)
        card, title, mmr = await asyncio.gather(card_task, title_task, mmr_task)

        if not mmr or "data" not in mmr:
            embed = request_embed(
                ctx=ctx,
                title="MMR Unavailable",
                description="Failed to fetch competitive data.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        mmr_data = mmr["data"]

        peak_data = mmr_data.get("peak") or {}
        peak_tier = peak_data.get("tier", {}).get("name", "Unrated")
        peak_rr = peak_data.get("rr", 0)
        peak_season = peak_data.get("season", {}).get("short", "N/A")

        current_data = mmr_data.get("current") or {}

        games_needed = current_data.get("games_needed_for_rating", 0)

        tier_name = f"Unrated ({games_needed} games needed)" if games_needed > 0 else current_data.get("tier", {}).get("name", "Unrated")

        rr = current_data.get("rr", 0)
        shields = current_data.get("rank_protection_shields", 0)

        episodes: dict[str, list[dict]] = defaultdict(list)

        for season in mmr_data.get("seasonal", []):
            short = season.get("season", {}).get("short", "").upper()

            if len(short) < 3:
                continue

            episode = short[:-2]
            episodes[episode].append(season)

        embed = request_embed(
            ctx=ctx,
            title=f"{name}#{tag} . {title or ''}",
            description=f"**{tier_name.upper()}**\n{shields} 🛡️ `{rr_bar(rr)}`",
        )

        embed.colour = rank_color(tier_name)

        embed.add_field(
            name="Account",
            value=f"Level: `{account_level}`\nRegion: `{(region or '').upper()}`",
            inline=True,
        )

        embed.add_field(
            name="Peak Rank",
            value=f"{peak_tier} ({peak_season.upper()})\nRR: `{peak_rr}`",
            inline=False,
        )

        current_episode = 0
        match = re.match(r"E(\d+)A\d+", peak_season)
        if match:
            current_episode = int(match.group(1))

        for episode in sorted(
            episodes,
            key=lambda e: int(e[1:]) if e[1:].isdigit() else 0,
        ):
            if not episode[1:].isdigit():
                continue

            episode_num = int(episode[1:])
            acts = episodes[episode]

            max_acts = max_acts_for_episode(episode_num)
            act_map: dict[int, int | None] = {}

            for act in acts:
                short = act.get("season", {}).get("short", "")

                if not short or not short[-1].isdigit():
                    continue

                act_index = int(short[-1])
                act_map[act_index] = (act.get("end_tier") or {}).get("id")

            last_act = max_acts if episode_num < current_episode else max(act_map, default=0)

            if last_act == 0:
                continue

            emoji_row = "".join(rank_emoji_from_tier(act_map.get(i)) for i in range(1, last_act + 1))

            embed.add_field(
                name=f"Episode {episode_num}",
                value=emoji_row,
                inline=True,
            )

        tier_id = current_data.get("tier", {}).get("id")

        if isinstance(tier_id, int):
            rank_url = await self.valorant_api.get_rank_url(tier_id)
            if rank_url:
                embed.set_thumbnail(url=rank_url)

        if card:
            embed.set_image(url=card)

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VProfile(bot))
