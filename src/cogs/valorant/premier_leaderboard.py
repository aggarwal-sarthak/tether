from __future__ import annotations

from typing import Literal

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import default_region
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.pagination import SimplePagination

_TEAM_LIMIT = 50
_PAGE_SIZE = 10


class VPremierLeaderboard(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vpremierlb",
        description="Show the Valorant Premier leaderboard for a region",
        aliases=["vpremierleaderboard", "vpremiertop"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vpremierlb(self, ctx: commands.Context, region: Literal["na", "eu", "ap", "kr", "br", "latam"] | None = None) -> None:
        await defer_interaction(ctx)
        region = await default_region(self.bot, ctx.author.id, region)

        result = await self.bot.henrik.get_premier_leaderboard(region)
        teams = ((result or {}).get("data") or [])[:_TEAM_LIMIT]
        if not teams:
            embed = request_embed(ctx=ctx, title="Leaderboard Unavailable", description="Failed to fetch the Premier leaderboard.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        pages = []
        for start in range(0, len(teams), _PAGE_SIZE):
            lines = [
                f"`#{t.get('ranking', '?')}` **{t.get('name', '?')}#{t.get('tag', '')}** · "
                f"{t.get('wins', 0)}W-{t.get('losses', 0)}L · {t.get('score', 0)} pts · Div {t.get('division', '?')}"
                for t in teams[start : start + _PAGE_SIZE]
            ]
            pages.append(request_embed(ctx=ctx, title=f"Premier Leaderboard . {region.upper()}", description="\n".join(lines)))

        await SimplePagination(pages=pages).start(ctx, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VPremierLeaderboard(bot))
