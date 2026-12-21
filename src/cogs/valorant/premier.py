from __future__ import annotations

import asyncio

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import resolve_riot_id
from src.core.utils.send import defer_interaction, send_msg

_HISTORY_COUNT = 5


def _points_line(match: dict) -> str:
    change = (match.get("points_after") or 0) - (match.get("points_before") or 0)
    return f"`{change:+d}` pts → {match.get('points_after', 0)}"


class VPremier(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vpremier",
        description="Look up a Valorant Premier team by name#tag",
        aliases=["vteam", "vpremierteam"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vpremier(self, ctx: commands.Context, team: str) -> None:
        await defer_interaction(ctx)

        parsed = await resolve_riot_id(ctx, team)
        if parsed is None:
            return
        name, tag = parsed

        team_result, history_result = await asyncio.gather(
            self.bot.henrik.get_premier_team(name, tag),
            self.bot.henrik.get_premier_history(name, tag),
        )
        data = (team_result or {}).get("data")
        if not data:
            embed = request_embed(ctx=ctx, title="Team Not Found", description="No Premier team matches that name and tag.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        stats = data.get("stats") or {}
        placement = data.get("placement") or {}
        members = [f"{m['name']}#{m.get('tag', '')}" for m in data.get("member") or [] if m.get("name")]
        league = ((history_result or {}).get("data") or {}).get("league_matches") or []

        embed = request_embed(ctx=ctx, title=f"{data.get('name', name)}#{data.get('tag', tag)} . Premier")
        embed.add_field(
            name="Record",
            value=f"{stats.get('wins', 0)}W - {stats.get('losses', 0)}L\nRounds: {stats.get('rounds_won', 0)}-{stats.get('rounds_lost', 0)}",
            inline=True,
        )
        embed.add_field(
            name="Placement",
            value=f"{placement.get('conference', 'N/A')} · Div {placement.get('division', '?')}\n#{placement.get('place', '?')} · {placement.get('points', 0)} pts",
            inline=True,
        )
        if members:
            embed.add_field(name="Members", value="\n".join(members)[:1024], inline=False)
        if league:
            embed.add_field(
                name="Recent League Matches",
                value="\n".join(_points_line(m) for m in league[-_HISTORY_COUNT:][::-1]),
                inline=False,
            )

        icon = (data.get("customization") or {}).get("image")
        if icon:
            embed.set_thumbnail(url=icon)

        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VPremier(bot))
