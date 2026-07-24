from __future__ import annotations

from typing import TYPE_CHECKING

import discord

from src.constants.emojis import MESSAGE_EMOJIS
from src.constants.views import DEFAULT_TIMEOUT
from src.core.embed.base import base_embed
from src.core.views.base import TetherView

if TYPE_CHECKING:
    from src.cogs.utility.redeem import RedeemItem, RedeemVariant


class VariantSelect(discord.ui.Select):
    def __init__(self, item: "RedeemItem", balance: int) -> None:
        options = [
            discord.SelectOption(
                label=v.label,
                description=f"{v.cost} vote{'s' if v.cost != 1 else ''}",
                value=str(i),
                emoji="🗳️",
            )
            for i, v in enumerate(item.variants)
            if v.cost <= balance
        ]
        super().__init__(
            placeholder="Choose a duration...",
            min_values=1,
            max_values=1,
            options=options,
        )
        self.item = item

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if not isinstance(view, StoreView):
            return

        variant = self.item.variants[int(self.values[0])]
        view.selected_variant = variant
        view.selected_item = self.item

        embed = base_embed(
            title=f"Confirm - {self.item.name}",
            description=(
                f"**Duration:** {variant.label}\n"
                f"**Cost:** {variant.cost} vote{'s' if variant.cost != 1 else ''}\n"
                f"**Your balance:** {view.balance} votes\n\n"
                f"Confirm your redemption?"
            ),
        )

        view.clear_items()
        view.add_item(ConfirmButton())
        view.add_item(CancelButton())

        await interaction.response.edit_message(embed=embed, view=view)


class ItemSelect(discord.ui.Select):
    def __init__(self, items: list["RedeemItem"], balance: int) -> None:
        options = [
            discord.SelectOption(
                label=item.name,
                description=item.description,
                value=str(i),
                emoji=item.emoji,
            )
            for i, item in enumerate(items)
        ]
        super().__init__(
            placeholder="Choose a redemption...",
            min_values=1,
            max_values=1,
            options=options,
        )
        self.items = items
        self.balance = balance

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if not isinstance(view, StoreView):
            return

        item = self.items[int(self.values[0])]
        affordable = [v for v in item.variants if v.cost <= self.balance]

        if not affordable:
            await interaction.response.send_message(
                f"{MESSAGE_EMOJIS.failed} You don't have enough votes for any **{item.name}** option.",
                ephemeral=True,
            )
            return

        embed = base_embed(
            title=item.name,
            description=f"{item.description}\n\nYour balance: **{self.balance} votes**\n\nSelect a duration:",
        )

        view.clear_items()
        view.add_item(VariantSelect(item, self.balance))
        view.add_item(BackButton())

        await interaction.response.edit_message(embed=embed, view=view)


class ConfirmButton(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Confirm", style=discord.ButtonStyle.green)

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if not isinstance(view, StoreView):
            return

        view.confirmed = True
        view.stop()
        await interaction.response.defer()


class CancelButton(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Cancel", style=discord.ButtonStyle.red)

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if not isinstance(view, StoreView):
            return

        view.confirmed = False
        view.stop()
        await interaction.response.edit_message(
            content="Redemption cancelled.",
            embed=None,
            view=None,
        )


class BackButton(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Back", style=discord.ButtonStyle.secondary)

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if not isinstance(view, StoreView):
            return

        view.clear_items()
        view.add_item(ItemSelect(view.store_items, view.balance))

        embed = view.store_embed()
        await interaction.response.edit_message(embed=embed, view=view)


class StoreView(TetherView):
    def __init__(
        self,
        owner_id: int,
        balance: int,
        store_items: list["RedeemItem"],
    ) -> None:
        super().__init__(timeout=DEFAULT_TIMEOUT)
        self.owner_id = owner_id
        self.balance = balance
        self.store_items = store_items

        self.confirmed: bool = False
        self.selected_item: "RedeemItem | None" = None
        self.selected_variant: "RedeemVariant | None" = None

        self.add_item(ItemSelect(store_items, balance))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "This store is not for you.",
                ephemeral=True,
            )
            return False
        return True

    def store_embed(self) -> discord.Embed:
        lines = []
        for item in self.store_items:
            variants_str = " · ".join(f"{v.label} ({v.cost}v)" for v in item.variants)
            lines.append(
                f"{item.emoji} **{item.name}** - {variants_str}\n{item.description}"
            )

        embed = base_embed(
            title="Redemption Store",
            description=(
                f"Your balance: **{self.balance} votes**\n\n" + "\n\n".join(lines)
            ),
        )
        return embed
