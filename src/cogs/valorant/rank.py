from __future__ import annotations

import asyncio
import io

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.checks.vote import require_vote
from src.core.embed.factory import request_embed
from src.core.utils.rank_graph import render_rank_graph
from src.core.utils.riot import resolve_valorant_account
from src.core.utils.send import defer_interaction, send_msg
from src.core.utils.valorant_image import build_rank_icon_map

_MIN_ACT_SHORT_LEN = 4


def _parse_act_key(short: str) -> tuple[int, int] | None:
    s = short.upper()
    if len(s) < _MIN_ACT_SHORT_LEN or s[0] != "E" or "A" not in s:
        return None
    try:
        ep_str, act_str = s[1:].split("A", 1)
        return int(ep_str), int(act_str)
    except ValueError:
        return None


_RANK_ICON_SIZE = 64


class VRank(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._rank_icon_cache: dict | None = None

    async def _get_rank_icon_map(self) -> dict:
        if self._rank_icon_cache is None:
            rank_map = await self.bot.valorant_api.get_rank_map()
            icons = await build_rank_icon_map(rank_map, self.bot.valorant_api.session)
            self._rank_icon_cache = {
                tier_id: img.resize((_RANK_ICON_SIZE, _RANK_ICON_SIZE))
                for tier_id, img in icons.items()
            }
        return self._rank_icon_cache

    @commands.hybrid_command(
        name="vrank",
        description="Show Valorant rank history graph across all acts",
        aliases=["vrankgraph", "vrankchart", "vhistory"],
        ignore_extra=False,
    )
    @require_permissions()
    @require_vote()
    @hybrid_cooldown(1, 60)
    async def vrank(self, ctx: commands.Context, riot: str | None = None) -> None:
        await defer_interaction(ctx)

        account = await resolve_valorant_account(ctx, self.bot, riot)
        if account is None:
            return

        data = account["data"]
        region = data["region"]
        name = data["name"]
        tag = data["tag"]

        platforms = data.get("platforms") or []
        if not platforms:
            embed = request_embed(
                ctx=ctx,
                title="No Platform Data",
                description="No platform information is available for this account.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        platform = platforms[0]
        mmr = await self.bot.henrik.get_mmr(region, platform, name, tag)

        if not mmr or "data" not in mmr:
            embed = request_embed(
                ctx=ctx,
                title="MMR Unavailable",
                description="Failed to fetch competitive data.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        mmr_data = mmr["data"]
        seasonal = mmr_data.get("seasonal") or []

        acts: list[tuple[tuple[int, int], str, int]] = []
        for season in seasonal:
            short = (season.get("season") or {}).get("short", "")
            key = _parse_act_key(short)
            if key is None:
                continue
            end_tier = season.get("end_tier") or {}
            tier_id = end_tier.get("id")
            tier_name = end_tier.get("name", "Unrated")
            if tier_id is None:
                continue
            acts.append((key, tier_name, tier_id))

        acts.sort(key=lambda a: a[0])

        if not acts:
            embed = request_embed(
                ctx=ctx,
                title="No Act History",
                description="No ranked act data found for this account.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        current_data = mmr_data.get("current") or {}
        current_tier = (current_data.get("tier") or {}).get("name", "Unrated")
        current_rr = current_data.get("rr", 0) or 0

        act_labels = [f"E{k[0]}A{k[1]}" for k, _, _ in acts]
        tier_names = [n for _, n, _ in acts]
        tier_ids = [i for _, _, i in acts]

        rank_icon_map = await self._get_rank_icon_map()

        try:
            image_bytes = await asyncio.get_running_loop().run_in_executor(
                None,
                render_rank_graph,
                act_labels,
                tier_names,
                tier_ids,
                rank_icon_map,
                f"{name}#{tag}",
                current_tier,
                current_rr,
            )
        except Exception:
            embed = request_embed(
                ctx=ctx,
                title="Render Failed",
                description="Failed to generate rank graph.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        file = discord.File(io.BytesIO(image_bytes), filename="rank_history.png")
        await send_msg(ctx, file=file, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VRank(bot))
