from __future__ import annotations

from datetime import datetime

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.pagination import SimplePagination

_EVENT_COUNT = 10


def _event_line(event: dict) -> str:
    teams = (event.get("match") or {}).get("teams") or []
    if len(teams) == 2:
        a, b = teams
        if event.get("state") == "completed":
            matchup = f"{a.get('code') or a.get('name')} {a.get('game_wins', 0)}-{b.get('game_wins', 0)} {b.get('code') or b.get('name')}"
        else:
            matchup = f"{a.get('code') or a.get('name')} vs {b.get('code') or b.get('name')}"
    else:
        matchup = "TBD"
    league = (event.get("league") or {}).get("name", "")
    when = ""
    if event.get("date"):
        when = f" · {discord.utils.format_dt(datetime.fromisoformat(event['date']), 'R')}"
    live = " 🔴 LIVE" if event.get("state") == "inProgress" else ""
    return f"**{matchup}** · {league}{when}{live}"


class VEsports(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vesports",
        description="Show upcoming and live Valorant esports matches",
        aliases=["vvct", "vschedule"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vesports(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        result = await self.bot.henrik.get_esports_schedule()
        events = [e for e in (result or {}).get("data") or [] if e.get("state") != "completed"]
        events.sort(key=lambda e: e.get("date") or "")
        if not events:
            embed = request_embed(ctx=ctx, title="No Upcoming Matches", description="No upcoming esports matches found.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        pages = [
            request_embed(
                ctx=ctx,
                title="Valorant Esports . Upcoming",
                description="\n".join(_event_line(e) for e in events[start : start + _EVENT_COUNT]),
            )
            for start in range(0, len(events), _EVENT_COUNT)
        ]
        await SimplePagination(pages=pages).start(ctx, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VEsports(bot))
