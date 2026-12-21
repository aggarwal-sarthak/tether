from __future__ import annotations

import asyncio

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import resolve_valorant_account
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.pagination import SimplePagination

_ACCOLADE_COUNT = 15


def _accolade_line(accolade: dict) -> str:
    label = (accolade.get("type") or accolade.get("id") or "unknown").replace("_", " ").title()
    best = accolade.get("best_value")
    best_text = f" · best `{best:g}`" if isinstance(best, (int, float)) else ""
    return f"**{label}** × {accolade.get('count', 0)}{best_text}"


class VAccolades(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vaccolades",
        description="Show all-time Valorant match accolades",
        aliases=["vawards", "vgoldstars"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vaccolades(self, ctx: commands.Context, riot: str | None = None) -> None:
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

        result, card = await asyncio.gather(
            self.bot.henrik.get_accolades(data["region"], platforms[0], data["name"], data["tag"]),
            self.bot.valorant_api.get_card(data.get("card"), "smallArt"),
        )
        summary = ((result or {}).get("data") or {}).get("summary") or {}
        accolades = sorted(summary.get("all_time") or [], key=lambda a: a.get("count", 0), reverse=True)
        if not accolades:
            embed = request_embed(ctx=ctx, title="No Accolades", description="No accolades are available for this account.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        pages = []
        for start in range(0, len(accolades), _ACCOLADE_COUNT):
            embed = request_embed(
                ctx=ctx,
                title=f"{data['name']}#{data['tag']} . Accolades",
                description="\n".join(_accolade_line(a) for a in accolades[start : start + _ACCOLADE_COUNT]),
            )
            if card:
                embed.set_thumbnail(url=card)
            pages.append(embed)

        await SimplePagination(pages=pages).start(ctx, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VAccolades(bot))
