from __future__ import annotations

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.services.henrik import HenrikClient
from src.core.services.valorant import ValorantAPIClient
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.valorant_store import BundleView


class VStore(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @property
    def henrik(self) -> HenrikClient:
        return self.bot.henrik

    @property
    def valorant_api(self) -> ValorantAPIClient:
        return self.bot.valorant_api

    @commands.hybrid_command(
        name="vstore",
        description="View the current Valorant featured store bundles",
        aliases=["vshop", "valorantstore"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vstore(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        store_data = await self.henrik.get_store()
        if not store_data:
            await send_msg(
                ctx,
                embed=request_embed(
                    ctx=ctx,
                    title="Store Unavailable",
                    description="Failed to fetch store data. The profile may be private or the account has not logged in recently.",
                ),
                ephemeral=ctx.interaction is not None,
            )
            return

        bundles: list[dict] = store_data.get("data") or []
        if not bundles:
            await send_msg(
                ctx,
                embed=request_embed(
                    ctx=ctx,
                    title="No Bundles Found",
                    description="No bundles are currently featured in the store.",
                ),
                ephemeral=ctx.interaction is not None,
            )
            return

        bundle_infos: list[dict] = [await self.valorant_api.get_bundle(b.get("bundle_uuid", "")) or {} for b in bundles]

        view = BundleView(
            ctx=ctx,
            bundles=bundles,
            bundle_infos=bundle_infos,
            author_id=ctx.author.id,
        )

        message = await send_msg(
            ctx,
            embed=view.current_embed(),
            view=view,
            ephemeral=ctx.interaction is not None,
        )

        if ctx.interaction:
            view._message = await ctx.interaction.original_response()
        else:
            view._message = message


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VStore(bot))
