from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import TYPE_CHECKING

import discord
from discord.ext import commands

from src.constants.valorant_ranks import RANK
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from src.core.services.henrik import HenrikClient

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
    return int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)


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
    filled = int((current / total) * length)
    return f"{'█' * filled}{'░' * (length - filled)} {current}/{total} RR"


class VAccount(commands.Cog):
    def __init__(
        self,
        bot: commands.Bot,
    ) -> None:
        self.bot = bot

    @property
    def henrik(self) -> HenrikClient:
        return self.bot.henrik

    @commands.hybrid_command(
        name="vaccount",
        description="View a Valorant account profile and rank",
        aliases=["valacc", "vacc", "valorantaccount"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vaccount(
        self,
        ctx: commands.Context,
        riot_name: str,
        riot_tag: str,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        account = await self.henrik.get_account(riot_name, riot_tag)

        if account is None or account.get("data") is None:
            await send_msg(
                ctx,
                content="Account not found or profile is private.",
                ephemeral=ctx.interaction is not None,
            )
            return

        account_data = account["data"]
        region = account_data["region"]
        account_level = account_data["account_level"]
        name = account_data["name"]
        tag = account_data["tag"]
        platform = account_data["platforms"][0]

        rank_map_task = self.henrik.get_rank_map()
        card_task = self.henrik.get_card(account_data.get("card"), "wideArt")
        title_task = self.henrik.get_title(account_data.get("title"))
        mmr_task = self.henrik.get_mmr(region, platform, riot_name, riot_tag)

        rank_map, card, title, mmr = await asyncio.gather(
            rank_map_task,
            card_task,
            title_task,
            mmr_task,
        )

        mmr_data = mmr["data"]

        peak_data = mmr_data["peak"]
        peak_tier = peak_data["tier"]["name"]
        peak_rr = peak_data["rr"]
        peak_season = peak_data["season"]["short"]

        current_data = mmr_data["current"]
        games_needed = current_data["games_needed_for_rating"]

        tier_name = f"Unrated ({games_needed} games needed)" if games_needed > 0 else current_data["tier"]["name"]

        rr = current_data["rr"]
        shields = current_data["rank_protection_shields"]

        episodes: dict[str, list[dict]] = defaultdict(list)

        for season in mmr_data["seasonal"]:
            short = season["season"]["short"].upper()
            episode = short[:-2]
            episodes[episode].append(season)

        embed = request_embed(
            ctx=ctx,
            title=f"{name}#{tag} . {title}",
            description=f"**{tier_name.upper()}**\n{shields} 🛡️ `{rr_bar(rr)}`",
        )

        embed.colour = rank_color(tier_name)

        embed.add_field(
            name="Account",
            value=f"Level: `{account_level}`\nRegion: `{region.upper()}`",
            inline=True,
        )

        embed.add_field(
            name="Peak Rank",
            value=f"{peak_tier} ({peak_season.upper()})\nRR: `{peak_rr}`",
            inline=False,
        )

        current_episode = int(peak_season[1])

        for episode in sorted(episodes, key=lambda e: int(e[1:])):
            episode_num = int(episode[1:])
            acts = episodes[episode]

            max_acts = max_acts_for_episode(episode_num)
            act_map: dict[int, int | None] = {}

            for act in acts:
                act_index = int(act["season"]["short"][-1])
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

        rank_url = rank_map.get(current_data["tier"]["id"])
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
    await bot.add_cog(VAccount(bot))
