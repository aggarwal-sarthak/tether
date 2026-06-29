from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING, Any

import discord
from discord import ButtonStyle, Embed, Interaction
from discord.ui import Button, button

from src.config.env import UPDATELOG_COLLECTION
from src.constants.channels import LOG_CHANNELS
from src.core.embed.base import base_embed
from src.core.storage.updatelog import has_guild_seen, mark_guild_seen
from src.core.views.base import TetherView

if TYPE_CHECKING:
    from src.core.bot import Tether


def _notification_embed() -> Embed:
    embed = base_embed(
        title="New Update Available",
        description="There's a new update from the developers. Click **Open** to view it.",
    )
    return embed


def _updatelog_embed(embed_data: dict[str, Any]) -> Embed:
    return Embed.from_dict(embed_data)


class UpdatelogNotificationView(TetherView):
    def __init__(self, *, user_id: int, guild_id: int, embed_data: dict[str, Any]) -> None:
        super().__init__(timeout=120.0)
        self._user_id = user_id
        self._guild_id = guild_id
        self._embed_data = embed_data

    async def interaction_check(self, interaction: Interaction) -> bool:
        if interaction.user.id != self._user_id:
            await interaction.response.send_message("This is not for you.", ephemeral=True)
            return False
        return True

    @button(label="Open", style=ButtonStyle.blurple)
    async def open_callback(self, interaction: Interaction, btn: Button) -> None:
        bot: Tether = interaction.client
        await mark_guild_seen(bot, self._guild_id)

        embed = _updatelog_embed(self._embed_data)
        for item in self.children:
            item.disabled = True

        with suppress(discord.HTTPException):
            await interaction.response.edit_message(embed=embed, view=self)

        if LOG_CHANNELS.UPDATE_LOGS:
            log_channel = bot.get_channel(LOG_CHANNELS.UPDATE_LOGS)
            if log_channel is not None:
                guild = bot.get_guild(self._guild_id)
                guild_name = guild.name if guild else f"Guild {self._guild_id}"
                log_embed = base_embed(
                    description=f"**{interaction.user}** (`{interaction.user.id}`) opened the update log in **{guild_name}** (`{self._guild_id}`)",
                )
                with suppress(discord.HTTPException):
                    await log_channel.send(embed=log_embed)

        self.stop()

    @button(label="Dismiss", style=ButtonStyle.grey)
    async def dismiss_callback(self, interaction: Interaction, btn: Button) -> None:
        with suppress(discord.HTTPException):
            await interaction.message.delete()
        self.stop()


async def maybe_send_updatelog_notification(
    bot: "Tether",
    ctx: discord.Message | None,
    *,
    channel: discord.abc.Messageable,
    user_id: int,
    guild_id: int,
    interaction: discord.Interaction | None,
) -> None:
    doc = await bot.mongo.collection(UPDATELOG_COLLECTION).find_one({"_id": "active"})
    if doc is None:
        return

    if await has_guild_seen(bot, guild_id):
        return

    embed_data: dict[str, Any] = doc.get("embed_data", {})
    view = UpdatelogNotificationView(
        user_id=user_id,
        guild_id=guild_id,
        embed_data=embed_data,
    )
    notification = _notification_embed()

    if interaction is not None and not interaction.response.is_done():
        with suppress(discord.HTTPException):
            msg = await interaction.followup.send(embed=notification, view=view, ephemeral=True, wait=True)
            view.message = msg
    else:
        with suppress(discord.HTTPException):
            msg = await channel.send(embed=notification, view=view)
            view.message = msg
