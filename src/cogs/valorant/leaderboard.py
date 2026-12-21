from __future__ import annotations

import asyncio
from typing import Literal

from discord.ext import commands

from src.cogs.valorant.profile import rank_emoji_from_tier
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.users import get_user_valorant
from src.core.utils.riot import default_region
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.pagination import SimplePagination

_LEADERBOARD_SIZE = 50
_PAGE_SIZE = 10


def _player_line(p: dict) -> str:
    name = "Anonymous" if p.get("is_anonymized") or not p.get("name") else f"{p['name']}#{p.get('tag', '')}"
    return f"`#{p.get('leaderboard_rank')}` {rank_emoji_from_tier(p.get('tier'))} {name} · {p.get('rr', 0)} RR · {p.get('wins', 0)} wins"


class VLeaderboard(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vleaderboard",
        description="Show the top of the Valorant ranked leaderboard for a region",
        aliases=["vlb", "vtop"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vleaderboard(
        self,
        ctx: commands.Context,
        region: Literal["na", "eu", "ap", "kr", "br", "latam"] | None = None,
        platform: Literal["pc", "console"] = "pc",
    ) -> None:
        await defer_interaction(ctx)
        region = await default_region(self.bot, ctx.author.id, region)
        puuid = (await get_user_valorant(self.bot, ctx.author.id) or {}).get("puuid")

        result, own_result = await asyncio.gather(
            self.bot.henrik.get_leaderboard(region, platform, _LEADERBOARD_SIZE),
            self.bot.henrik.get_leaderboard(region, platform, 1, puuid) if puuid else asyncio.sleep(0),
        )
        players = ((result or {}).get("data") or {}).get("players") or []
        if not players:
            embed = request_embed(ctx=ctx, title="Leaderboard Unavailable", description="Failed to fetch leaderboard data.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        own_players = ((own_result or {}).get("data") or {}).get("players") or []
        own = next((p for p in own_players if puuid and p.get("puuid") == puuid), None)
        own_text = f"\n\n**You:** {_player_line(own)}" if own else ""

        pages = []
        for start in range(0, len(players), _PAGE_SIZE):
            lines = [_player_line(p) for p in players[start : start + _PAGE_SIZE]]
            pages.append(
                request_embed(
                    ctx=ctx,
                    title=f"Leaderboard . {region.upper()} {platform.upper()}",
                    description="\n".join(lines) + own_text,
                )
            )

        await SimplePagination(pages=pages).start(ctx, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VLeaderboard(bot))
