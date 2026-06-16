from __future__ import annotations

import asyncio
import contextlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

import discord
from discord.ext import commands, tasks

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.embed.base import base_embed
from src.core.embed.factory import request_embed
from src.core.storage.redeemables import (
    delete_redemptions_by_ids,
    ensure_redeemable_indexes,
    get_active_redemption,
    get_expired_redemptions,
    insert_redemption,
)
from src.core.storage.users import get_user_vote_balance, set_user_noprefix, spend_votes
from src.core.utils.send import defer_interaction, send_msg
from src.core.utils.users import get_or_fetch_user
from src.core.views.redeem import StoreView

if TYPE_CHECKING:
    from src.core.bot import Tether


@dataclass
class RedeemVariant:
    label: str
    days: int
    cost: int


@dataclass
class RedeemItem:
    id: str
    name: str
    description: str
    emoji: str
    variants: list[RedeemVariant] = field(default_factory=list)


STORE_ITEMS: list[RedeemItem] = [
    RedeemItem(
        id="noprefix",
        name="No Prefix",
        description="Use bot commands without a prefix.",
        emoji="⚡",
        variants=[
            RedeemVariant(label="7 Days", days=7, cost=5),
            RedeemVariant(label="30 Days", days=30, cost=20),
        ],
    ),
]


class Redeem(commands.Cog):
    def __init__(self, bot: "Tether") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        await ensure_redeemable_indexes(self.bot)
        self.check_expired.start()

    def cog_unload(self) -> None:
        self.check_expired.cancel()

    @tasks.loop(minutes=5)
    async def check_expired(self) -> None:
        expired = await get_expired_redemptions(self.bot)
        if not expired:
            return

        await asyncio.gather(
            *(
                asyncio.gather(
                    self._revoke(doc["user_id"], doc["type"]),
                    self._dm_expired(doc["user_id"], doc["type"]),
                    return_exceptions=True,
                )
                for doc in expired
            ),
            return_exceptions=True,
        )
        await delete_redemptions_by_ids(self.bot, [doc["_id"] for doc in expired])

    @check_expired.before_loop
    async def before_check(self) -> None:
        await self.bot.wait_until_ready()

    async def _revoke(self, user_id: int, redeem_type: str) -> None:
        if redeem_type == "noprefix":
            await set_user_noprefix(self.bot, user_id, enabled=False)
            self.bot.global_noprefix_users.discard(user_id)

    async def _dm_expired(self, user_id: int, redeem_type: str) -> None:
        user = await get_or_fetch_user(self.bot, user_id)
        if user is None:
            return

        item = next((i for i in STORE_ITEMS if i.id == redeem_type), None)
        name = item.name if item else redeem_type

        embed = base_embed(
            title="Redemption Expired",
            description=f"Your **{name}** redemption has expired.",
        )

        with contextlib.suppress(discord.HTTPException):
            await user.send(embed=embed)

    async def _apply(self, user_id: int, redeem_type: str) -> None:
        if redeem_type == "noprefix":
            await set_user_noprefix(self.bot, user_id, enabled=True)
            self.bot.global_noprefix_users.add(user_id)

    @commands.hybrid_command(
        name="redeem",
        description="Open the redemption store and spend your votes.",
    )
    @hybrid_cooldown(1, 10)
    async def redeem(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        vote_count, used_votes = await get_user_vote_balance(self.bot, ctx.author.id)
        balance = vote_count - used_votes

        if balance <= 0:
            embed = request_embed(
                ctx=ctx,
                title="Redemption Store",
                description=(
                    f"{MESSAGE_EMOJIS.failed} You have no votes to spend.\n\n"
                    f"Vote for the bot to earn votes."
                ),
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        view = StoreView(
            owner_id=ctx.author.id,
            balance=balance,
            store_items=STORE_ITEMS,
        )

        msg = await send_msg(
            ctx,
            embed=view.store_embed(),
            view=view,
            ephemeral=ctx.interaction is not None,
        )
        if msg is not None:
            view.message = msg
        elif ctx.interaction:
            view.message = await ctx.interaction.original_response()

        await view.wait()

        if not view.confirmed or view.selected_item is None or view.selected_variant is None:
            return

        item = view.selected_item
        variant = view.selected_variant

        existing = await get_active_redemption(self.bot, ctx.author.id, item.id)
        if existing:
            embed = request_embed(
                ctx=ctx,
                title="Already Active",
                description=(
                    f"{MESSAGE_EMOJIS.failed} You already have an active **{item.name}** redemption.\n\n"
                    f"**Expires:** <t:{int(existing['expires_at'].timestamp())}:R>"
                ),
            )
            if view.message:
                await view.message.edit(embed=embed, view=None)
            return

        spent = await spend_votes(self.bot, ctx.author.id, variant.cost)
        if not spent:
            embed = request_embed(
                ctx=ctx,
                title="Insufficient Votes",
                description=f"{MESSAGE_EMOJIS.failed} You no longer have enough votes to complete this purchase.",
            )
            if view.message:
                await view.message.edit(embed=embed, view=None)
            return

        expires_at = datetime.now(timezone.utc) + timedelta(days=variant.days)
        await insert_redemption(self.bot, ctx.author.id, item.id, expires_at)
        await self._apply(ctx.author.id, item.id)

        embed = request_embed(
            ctx=ctx,
            title="Redemption Successful",
            description=(
                f"{MESSAGE_EMOJIS.success} **{item.name}** activated for **{variant.label}**.\n\n"
                f"**Expires:** <t:{int(expires_at.timestamp())}:R>\n"
                f"**Votes spent:** {variant.cost}\n"
                f"**Remaining balance:** {balance - variant.cost} votes"
            ),
        )

        if view.message:
            await view.message.edit(embed=embed, view=None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Redeem(bot))
