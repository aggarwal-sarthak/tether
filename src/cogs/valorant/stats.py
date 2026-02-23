from __future__ import annotations

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.services.henrik import HenrikClient
from src.core.services.rengar import RengarClient
from src.core.utils.send import send_msg


class VStats(commands.Cog):
    def __init__(
        self,
        bot: commands.Bot,
        henrik: HenrikClient,
        rengar: RengarClient,
    ) -> None:
        self.bot = bot
        self.henrik = henrik
        self.rengar = rengar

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
        name = account_data.get("name")
        tag = account_data.get("tag")
        card = await self.henrik.get_card(account_data.get("card"), "smallArt")
        title = await self.henrik.get_title(account_data.get("title"))

        if not account_data:
            await send_msg(
                ctx,
                content="Account not found or profile is private.",
                ephemeral=ctx.interaction is not None,
            )
            return

        metrics = await self.rengar.get_stats(riot_name, riot_tag)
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
    henrik = HenrikClient()
    rengar = RengarClient()
    await bot.add_cog(VStats(bot, henrik, rengar))
