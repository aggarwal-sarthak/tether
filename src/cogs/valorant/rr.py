from __future__ import annotations

import asyncio
import io
from datetime import datetime

import discord
from discord.ext import commands

from src.cogs.valorant.profile import rank_color, rank_emoji_from_tier, rr_bar
from src.core.utils.rank_graph import render_rr_graph
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import resolve_valorant_account
from src.core.utils.send import defer_interaction, send_msg

_HISTORY_SIZE = 10


def _rr_line(entry: dict) -> str:
    change = entry.get("last_change") or 0
    tier = entry.get("tier") or {}
    map_name = (entry.get("map") or {}).get("name", "Unknown")
    when = ""
    if entry.get("date"):
        when = f" · {discord.utils.format_dt(datetime.fromisoformat(entry['date']), 'R')}"
    return f"`{change:+d}` {rank_emoji_from_tier(tier.get('id'))} {entry.get('rr', 0)} RR · {map_name}{when}"


class VRR(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vrr",
        description="Show RR gained or lost in recent competitive matches",
        aliases=["vrrhistory", "vmmrhistory"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vrr(self, ctx: commands.Context, riot: str | None = None) -> None:
        await defer_interaction(ctx)

        account = await resolve_valorant_account(ctx, self.bot, riot)
        if account is None:
            return

        data = account["data"]
        platforms = data.get("platforms") or []
        if not platforms:
            embed = request_embed(ctx=ctx, title="No Platform Data", description="No platform information is available for this account.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        result = await self.bot.henrik.get_mmr_history(data["region"], platforms[0], data["name"], data["tag"])
        history = ((result or {}).get("data") or {}).get("history") or []
        if not history:
            embed = request_embed(ctx=ctx, title="No RR History", description="No recent competitive matches found.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        history.sort(key=lambda e: e.get("date") or "", reverse=True)
        recent = history[:_HISTORY_SIZE]
        net = sum(e.get("last_change") or 0 for e in recent)
        latest = recent[0]
        tier = latest.get("tier") or {}
        embed = request_embed(
            ctx=ctx,
            title=f"{data['name']}#{data['tag']} . RR History",
            description=f"**{tier.get('name', 'Unrated').upper()}** `{rr_bar(latest.get('rr') or 0)}`\n\n"
            + "\n".join(_rr_line(e) for e in recent)
            + f"\n\nNet over {len(recent)} matches: `{net:+d}` RR",
        )
        embed.colour = rank_color(tier.get("name", ""))
        if isinstance(tier.get("id"), int):
            rank_url = await self.bot.valorant_api.get_rank_url(tier["id"])
            if rank_url:
                embed.set_thumbnail(url=rank_url)

        oldest_first = recent[::-1]
        file = None
        try:
            image_bytes = await asyncio.get_running_loop().run_in_executor(
                None,
                render_rr_graph,
                [(e.get("map") or {}).get("name", "?") for e in oldest_first],
                [e.get("elo") or 0 for e in oldest_first],
                [e.get("last_change") or 0 for e in oldest_first],
                f"{data['name']}#{data['tag']}",
            )
            file = discord.File(io.BytesIO(image_bytes), filename="rr_history.png")
            embed.set_image(url="attachment://rr_history.png")
        except Exception:
            file = None
        await send_msg(ctx, embed=embed, file=file, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VRR(bot))
