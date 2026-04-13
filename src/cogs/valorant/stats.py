from __future__ import annotations

import asyncio

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.services.henrik import HenrikClient
from src.core.services.rengar import RengarClient
from src.core.services.valorant import ValorantAPIClient
from src.core.utils.riot import resolve_valorant_account
from src.core.utils.send import defer_interaction, send_msg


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

    @property
    def valorant_api(self) -> ValorantAPIClient:
        return self.bot.valorant_api

    @commands.hybrid_command(
        name="vstats",
        description="View current act competitive performance statistics",
        aliases=["vcompetitive", "vcomp", "valorantstats"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vstats(
        self,
        ctx: commands.Context,
        riot: str | None = None,
    ) -> None:
        await defer_interaction(ctx)

        account = await resolve_valorant_account(ctx, self.bot, riot)
        if account is None:
            return

        account_data = account["data"]
        name = account_data["name"]
        tag = account_data["tag"]

        card_task = self.valorant_api.get_card(account_data.get("card"), "smallArt")
        title_task = self.valorant_api.get_title(account_data.get("title"))
        stats_task = self.rengar.get_stats(name, tag)
        card, title, metrics = await asyncio.gather(card_task, title_task, stats_task)

        if not metrics:
            embed = request_embed(
                ctx=ctx,
                title="No Competitive Data",
                description="No competitive matches available for this act.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        embed = request_embed(
            ctx=ctx,
            title=f"{name}#{tag} . {title or ''}",
            description="Current Act Performance",
        )

        embed.add_field(
            name="Matches",
            value=metrics["matches"],
            inline=True,
        )
        embed.add_field(
            name="Kills",
            value=metrics["kills"],
            inline=True,
        )
        embed.add_field(
            name="Deaths",
            value=metrics["deaths"],
            inline=True,
        )
        embed.add_field(
            name="Assists",
            value=metrics["assists"],
            inline=True,
        )
        embed.add_field(
            name="KD",
            value=metrics["kd"],
            inline=True,
        )
        embed.add_field(
            name="ACS",
            value=metrics["acs"],
            inline=True,
        )
        embed.add_field(
            name="ADR",
            value=metrics["adr"],
            inline=True,
        )
        embed.add_field(
            name="HS",
            value=f"{metrics['hs']}%",
            inline=True,
        )

        if card:
            embed.set_thumbnail(url=card)

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VStats(bot))
