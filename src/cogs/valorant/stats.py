from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from src.core.services.henrik import HenrikClient
    from src.core.services.rengar import RengarClient


class VStats(commands.Cog):
    def __init__(
        self,
        bot: commands.Bot,
    ) -> None:
        self.bot = bot

    @property
    def henrik(self) -> HenrikClient:
        return self.bot.henrik

    @property
    def rengar(self) -> RengarClient:
        return self.bot.rengar

    @commands.hybrid_command(
        name="vstats",
        description="View current act competitive performance statistics",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vstats(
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
        name = account_data["name"]
        tag = account_data["tag"]

        card_task = self.henrik.get_card(
            account_data.get("card"),
            "smallArt",
        )
        title_task = self.henrik.get_title(account_data.get("title"))
        stats_task = self.rengar.get_stats(riot_name, riot_tag)

        card, title, metrics = await asyncio.gather(
            card_task,
            title_task,
            stats_task,
        )

        if not metrics:
            await send_msg(
                ctx,
                content="No competitive matches available.",
                ephemeral=ctx.interaction is not None,
            )
            return

        embed = request_embed(
            ctx=ctx,
            title=f"{name}#{tag} . {title}",
            description="",
        )

        embed.add_field(name="Matches", value=metrics["matches"], inline=True)
        embed.add_field(name="Kills", value=metrics["kills"], inline=True)
        embed.add_field(name="Deaths", value=metrics["deaths"], inline=True)
        embed.add_field(name="Assists", value=metrics["assists"], inline=True)
        embed.add_field(name="KD", value=metrics["kd"], inline=True)
        embed.add_field(name="ACS", value=metrics["acs"], inline=True)
        embed.add_field(name="ADR", value=metrics["adr"], inline=True)
        embed.add_field(name="HS", value=f"{metrics['hs']}%", inline=True)

        if card:
            embed.set_thumbnail(url=card)

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VStats(bot))
