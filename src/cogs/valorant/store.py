from __future__ import annotations

import contextlib
from datetime import datetime
from typing import TYPE_CHECKING

import discord
from discord.ext import commands
from discord.ui import Button, View

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

if TYPE_CHECKING:
    from src.core.services.henrik import HenrikClient
    from src.core.services.valorant import ValorantAPIClient

_ITEM_TYPE_LABELS: dict[str, str] = {
    "skin_level": "Weapon Skin",
    "player_card": "Player Card",
    "spray": "Spray",
    "buddy": "Gun Buddy",
    "flex": "Flex",
    "title": "Player Title",
}


def _type_label(raw: str) -> str:
    return _ITEM_TYPE_LABELS.get(raw, raw.replace("_", " ").title())


def _expiry_timestamps(expires_at: str) -> str:
    try:
        dt = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        unix = int(dt.timestamp())
        return f"<t:{unix}:R> · <t:{unix}:D>"
    except Exception:
        return "Unknown"


def _item_type_summary(items: list[dict]) -> str:
    counts: dict[str, int] = {}
    for item in items:
        label = _type_label(item.get("type", ""))
        counts[label] = counts.get(label, 0) + item.get("amount", 1)
    return " · ".join(f"{v}× {k}" for k, v in counts.items())


def build_bundle_embed(
    ctx: commands.Context,
    bundle: dict,
    bundle_info: dict,
    bundle_index: int,
    total_bundles: int,
) -> discord.Embed:
    bundle_price: int = bundle.get("bundle_price", 0)
    wholesale_only: bool = bundle.get("whole_sale_only", False)
    expires_at: str = bundle.get("expires_at", "")
    items: list[dict] = bundle.get("items", [])

    bundle_name: str = bundle_info.get("displayName") or "Unknown Bundle"
    bundle_image: str | None = bundle_info.get("displayIcon2") or bundle_info.get("displayIcon")
    logo_icon: str | None = bundle_info.get("logoIcon")
    vertical_promo: str | None = bundle_info.get("verticalPromoImage")

    base_total: int = sum(item.get("base_price", 0) * item.get("amount", 1) for item in items)
    saved: int = base_total - bundle_price
    embed = request_embed(ctx=ctx, title=bundle_name)

    embed.description = "\n".join(
        filter(
            None,
            [
                f"~~{base_total:,} VP~~ → **{bundle_price:,} VP**  `Save {saved:,} VP`",
                f"Expires {_expiry_timestamps(expires_at)}",
                "> Must be purchased as a whole." if wholesale_only else None,
            ],
        )
    )

    for item in items:
        name: str = item.get("name", "Unknown")
        base: int = item.get("base_price", 0)
        discounted: int = item.get("discounted_price", 0)
        discount_pct: int = int(item.get("discount_percent", 0) * 100)
        amount: int = item.get("amount", 1)
        is_promo: bool = item.get("promo_item", False)

        field_name = f"{'★ ' if is_promo else ''}{name}{f'  ×{amount}' if amount > 1 else ''}"
        embed.add_field(
            name=field_name,
            value=f"~~{base:,}~~ **{discounted:,} VP** `(-{discount_pct}%)`",
            inline=False,
        )

    footer_prefix = f"Bundle {bundle_index + 1} of {total_bundles}  ·  " if total_bundles > 1 else ""
    embed.set_footer(text=f"{footer_prefix}{_item_type_summary(items)}")

    if bundle_image:
        embed.set_image(url=bundle_image)

    if logo_icon or vertical_promo:
        embed.set_thumbnail(url=logo_icon or vertical_promo)

    return embed


def build_item_embed(
    ctx: commands.Context,
    item: dict,
    bundle_name: str,
    bundle_image: str | None,
    logo_icon: str | None,
    item_index: int,
    total_items: int,
    bundle_index: int,
    total_bundles: int,
) -> discord.Embed:
    name: str = item.get("name", "Unknown Item")
    base: int = item.get("base_price", 0)
    discounted: int = item.get("discounted_price", 0)
    discount_pct: int = int(item.get("discount_percent", 0) * 100)
    saved: int = base - discounted
    amount: int = item.get("amount", 1)
    type_label: str = _type_label(item.get("type", ""))
    item_image: str | None = item.get("image")
    is_promo: bool = item.get("promo_item", False)

    title = f"{'★ ' if is_promo else ''}{name}"

    description_lines = [
        f"~~{base:,} VP~~ → **{discounted:,} VP**",
        f"Saving **{saved:,} VP** `({discount_pct}% off)`",
    ]
    if amount > 1:
        description_lines.append(f"Quantity: **×{amount}**")

    embed = request_embed(ctx=ctx, title=title, description="\n".join(description_lines))

    author_kwargs: dict = {"name": bundle_name}
    if logo_icon:
        author_kwargs["icon_url"] = logo_icon
    embed.set_author(**author_kwargs)

    embed.add_field(name="Type", value=type_label, inline=True)
    embed.add_field(name="Item", value=f"{item_index + 1} of {total_items}", inline=True)

    if bundle_image:
        embed.set_thumbnail(url=bundle_image)

    if item_image:
        embed.set_image(url=item_image)

    footer_prefix = f"Bundle {bundle_index + 1} of {total_bundles}  ·  " if total_bundles > 1 else ""
    embed.set_footer(text=f"{footer_prefix}use ◀ ▶ to browse items")

    return embed


class BundleView(View):
    def __init__(
        self,
        *,
        ctx: commands.Context,
        bundles: list[dict],
        bundle_infos: list[dict],
        author_id: int,
    ) -> None:
        super().__init__(timeout=30)
        self.ctx = ctx
        self.bundles = bundles
        self.bundle_infos = bundle_infos
        self.author_id = author_id
        self.current_bundle: int = 0
        self.current_item: int | None = None
        self._message: discord.Message | None = None
        self._rebuild()

    @property
    def _bundle(self) -> dict:
        return self.bundles[self.current_bundle]

    @property
    def _bundle_info(self) -> dict:
        return self.bundle_infos[self.current_bundle]

    @property
    def _items(self) -> list[dict]:
        return self._bundle.get("items", [])

    @property
    def _bundle_name(self) -> str:
        return self._bundle_info.get("displayName") or "Unknown Bundle"

    @property
    def _bundle_image(self) -> str | None:
        return self._bundle_info.get("displayIcon2") or self._bundle_info.get("displayIcon")

    @property
    def _logo_icon(self) -> str | None:
        return self._bundle_info.get("logoIcon")

    @property
    def _bundle_uuid(self) -> str:
        return self._bundle.get("bundle_uuid", "")

    def current_embed(self) -> discord.Embed:
        if self.current_item is None:
            return build_bundle_embed(
                self.ctx,
                self._bundle,
                self._bundle_info,
                self.current_bundle,
                len(self.bundles),
            )
        return build_item_embed(
            self.ctx,
            self._items[self.current_item],
            self._bundle_name,
            self._bundle_image,
            self._logo_icon,
            self.current_item,
            len(self._items),
            self.current_bundle,
            len(self.bundles),
        )

    def _rebuild(self) -> None:
        self.clear_items()

        if len(self.bundles) > 1:
            for i in range(len(self.bundles)):
                btn: Button = Button(
                    label=str(i + 1),
                    style=discord.ButtonStyle.blurple if i == self.current_bundle else discord.ButtonStyle.secondary,
                    row=0,
                )
                btn.callback = self._bundle_callback(i)
                self.add_item(btn)

        items = self._items
        if items:
            on_overview = self.current_item is None

            prev_btn: Button = Button(
                label="◀",
                style=discord.ButtonStyle.secondary,
                disabled=on_overview or self.current_item == 0,
                row=1,
            )
            prev_btn.callback = self._prev_item_callback()
            self.add_item(prev_btn)

            if on_overview:
                mid_btn: Button = Button(
                    label=f"{len(items)} Items",
                    style=discord.ButtonStyle.secondary,
                    disabled=True,
                    row=1,
                )
            else:
                mid_btn = Button(
                    label=f"Item {self.current_item + 1}/{len(items)}  ·  Overview",
                    style=discord.ButtonStyle.secondary,
                    row=1,
                )
                mid_btn.callback = self._overview_callback()
            self.add_item(mid_btn)

            next_btn: Button = Button(
                label="▶",
                style=discord.ButtonStyle.secondary,
                disabled=not on_overview and self.current_item >= len(items) - 1,
                row=1,
            )
            next_btn.callback = self._next_item_callback()
            self.add_item(next_btn)

    def _bundle_callback(self, index: int):
        async def callback(interaction: discord.Interaction) -> None:
            self.current_bundle = index
            self.current_item = None
            self._rebuild()
            await interaction.response.edit_message(embed=self.current_embed(), view=self)

        return callback

    def _prev_item_callback(self):
        async def callback(interaction: discord.Interaction) -> None:
            if self.current_item is None:
                self.current_item = 0
            else:
                self.current_item = max(0, self.current_item - 1)
            self._rebuild()
            await interaction.response.edit_message(embed=self.current_embed(), view=self)

        return callback

    def _next_item_callback(self):
        async def callback(interaction: discord.Interaction) -> None:
            items = self._items
            if self.current_item is None:
                self.current_item = 0
            else:
                self.current_item = min(len(items) - 1, self.current_item + 1)
            self._rebuild()
            await interaction.response.edit_message(embed=self.current_embed(), view=self)

        return callback

    def _overview_callback(self):
        async def callback(interaction: discord.Interaction) -> None:
            self.current_item = None
            self._rebuild()
            await interaction.response.edit_message(embed=self.current_embed(), view=self)

        return callback

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True
        if self._message:
            with contextlib.suppress(discord.HTTPException):
                await self._message.edit(view=self)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(f"{MESSAGE_EMOJIS.failed} | This isn't your store view.", ephemeral=True)
            return False
        return True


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
    async def vstore(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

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
