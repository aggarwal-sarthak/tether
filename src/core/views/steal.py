import io
import re

import discord
from discord.ext import commands

from src.constants.views import DEFAULT_TIMEOUT
from src.core.embed.factory import request_embed
from src.core.views.base import TetherView

EMOJI_REGEX = re.compile(r"<(a?):(\w+):(\d+)>")


def _sanitize_emoji_name(name: str) -> str:
    name = name.lower()
    name = re.sub(r"[^a-z0-9_]", "_", name)
    name = name.strip("_")

    if not name:
        name = "emoji"

    if not name[0].isalpha():
        name = f"e_{name}"

    return name[:32]


def _resolve_name(base: str, existing: set[str]) -> str:
    if base not in existing:
        return base

    for i in range(2, 101):
        candidate = f"{base}_{i}"
        if candidate not in existing:
            return candidate

    raise RuntimeError("Failed to resolve unique name")


class StealView(TetherView):
    def __init__(
        self,
        *,
        ctx: commands.Context,
        image: bytes,
        name: str,
        is_animated: bool,
        source: str,
        emoji_available: bool,
        sticker_available: bool,
        sticker_description: str | None = None,
    ) -> None:
        super().__init__(timeout=DEFAULT_TIMEOUT)
        self.ctx = ctx
        self.image = image
        self.name = name
        self.is_animated = is_animated
        self.source = source
        self.sticker_description = sticker_description

        self.add_as_emoji.disabled = not emoji_available
        self.add_as_sticker.disabled = not sticker_available

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.ctx.author.id

    @discord.ui.button(label="Add as Emoji", style=discord.ButtonStyle.primary)
    async def add_as_emoji(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            return

        base = _sanitize_emoji_name(self.name)
        existing = {e.name for e in guild.emojis}
        final_name = _resolve_name(base, existing)

        emoji = await guild.create_custom_emoji(
            name=final_name,
            image=self.image,
            reason=f"Stolen by {interaction.user}",
        )

        embed = request_embed(ctx=self.ctx, title="Emoji Added")
        embed.description = f"{emoji} added successfully"

        await interaction.response.edit_message(embed=embed, view=None)

    @discord.ui.button(label="Add as Sticker", style=discord.ButtonStyle.secondary)
    async def add_as_sticker(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            return

        if self.source == "emoji" and self.is_animated:
            await interaction.response.send_message(
                "Animated emojis cannot be added as stickers.",
                ephemeral=True,
            )
            return

        existing = {s.name for s in guild.stickers}
        final_name = _resolve_name(self.name, existing)

        file = discord.File(
            fp=io.BytesIO(self.image),
            filename="sticker.png",
        )

        sticker = await guild.create_sticker(
            name=final_name,
            description=self.sticker_description or "Stolen asset",
            emoji="😈",
            file=file,
            reason=f"Stolen by {interaction.user}",
        )

        embed = request_embed(ctx=self.ctx, title="Sticker Added")
        embed.description = f"`{sticker.name}` added successfully"

        await interaction.response.edit_message(embed=embed, view=None)
