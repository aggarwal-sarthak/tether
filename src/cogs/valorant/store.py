from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from src.core.services.henrik import HenrikClient
    from src.core.services.valorant import ValorantAPIClient


def format_duration(seconds: int) -> str:
    hours, remainder = divmod(seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    if hours >= 24:
        days = hours // 24
        hours = hours % 24
        return f"{days}d {hours}h {minutes}m"
    return f"{hours}h {minutes}m"


class VStore(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.users = self.bot.mongo.db["users"]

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
    async def vstore(
        self,
        ctx: commands.Context,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        store_data = await self.henrik.get_store()

        if not store_data or "data" not in store_data:
            embed = request_embed(
                ctx=ctx,
                title="Store Unavailable",
                description="Failed to fetch store data. The profile may be private or the account has not logged in recently.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        featured = store_data["data"].get("FeaturedBundle")

        if not featured:
            embed = request_embed(
                ctx=ctx,
                title="No Featured Bundle",
                description="There is currently no featured bundle in the store.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        bundles = featured.get("Bundles") or []

        if not bundles:
            embed = request_embed(
                ctx=ctx,
                title="No Bundles Found",
                description="No bundles are currently featured in the store.",
            )
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )
            return

        embeds: list[discord.Embed] = []

        for bundle in bundles:
            bundle_id = bundle.get("ID", "")
            duration = bundle.get("DurationRemainingInSeconds", 0)
            total_discount = bundle.get("TotalDiscountPercent", 0)
            wholesale_only = bundle.get("WholesaleOnly", False)
            items = bundle.get("Items", [])

            bundle_info = await self.valorant_api.get_bundle(bundle_id)
            bundle_name = bundle_info.get("displayName", "Unknown Bundle") if bundle_info else "Unknown Bundle"
            bundle_image = bundle_info.get("displayIcon2") or bundle_info.get("displayIcon") if bundle_info else None

            base_total = sum(item.get("BasePrice", 0) for item in items)
            discounted_total = sum(item.get("DiscountedPrice", 0) for item in items)

            embed = request_embed(
                ctx=ctx,
                title=f"🛍️ {bundle_name}",
                description=(
                    f"**{int(total_discount * 100)}% off** — "
                    f"~~{base_total:,}~~ **{discounted_total:,} VP**\n"
                    f"⏳ Expires in `{format_duration(duration)}`" + ("\n> Bundle must be purchased as a whole." if wholesale_only else "")
                ),
            )

            embed.colour = discord.Colour.from_rgb(255, 70, 85)

            item_lines: list[str] = []
            for item in items:
                base = item.get("BasePrice", 0)
                discounted = item.get("DiscountedPrice", 0)
                discount_pct = int(item.get("DiscountPercent", 0) * 100)
                item_type_id = item.get("Item", {}).get("ItemTypeID", "")
                item_id = item.get("Item", {}).get("ItemID", "")

                item_name = await self.valorant_api.get_item_name(item_type_id, item_id)
                label = item_name or f"`{item_id[:8]}...`"

                item_lines.append(f"• **{label}** — ~~{base:,}~~ {discounted:,} VP (-{discount_pct}%)")

            if item_lines:
                embed.add_field(
                    name="Items",
                    value="\n".join(item_lines),
                    inline=False,
                )

            if bundle_image:
                embed.set_image(url=bundle_image)

            embeds.append(embed)

        for embed in embeds:
            await send_msg(
                ctx,
                embed=embed,
                ephemeral=ctx.interaction is not None,
            )


# async def setup(bot: commands.Bot) -> None:
#     await bot.add_cog(VStore(bot))
