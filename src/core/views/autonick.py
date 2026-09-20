from __future__ import annotations

import contextlib

import discord
from discord.ext import commands

from src.constants.views import MODAL_TIMEOUT
from src.core.embed.factory import request_embed
from src.core.storage.autonick import (
    add_autonick_config,
    build_autonick_config,
)
from src.core.views.base import TetherView
from src.core.storage.audit import record_audit


def calculate_priority(trigger: str) -> int:
    if trigger in ("role_add", "role_remove"):
        return 1
    return 10


class PrefixModal(discord.ui.Modal, title="Set Prefix"):
    prefix = discord.ui.TextInput(
        label="Prefix",
        max_length=16,
        required=False,
    )

    def __init__(self, builder: "AutoNickBuilder") -> None:
        super().__init__()
        self.builder = builder

    async def on_submit(
        self,
        interaction: discord.Interaction,
    ) -> None:
        value = self.prefix.value
        self.builder.state["prefix"] = value if value else None

        await interaction.response.edit_message(
            embed=self.builder.build_embed(),
            view=self.builder,
        )


class SuffixModal(discord.ui.Modal, title="Set Suffix"):
    suffix = discord.ui.TextInput(
        label="Suffix",
        max_length=16,
        required=False,
    )

    def __init__(self, builder: "AutoNickBuilder") -> None:
        super().__init__()
        self.builder = builder

    async def on_submit(
        self,
        interaction: discord.Interaction,
    ) -> None:
        value = self.suffix.value
        self.builder.state["suffix"] = value if value else None

        await interaction.response.edit_message(
            embed=self.builder.build_embed(),
            view=self.builder,
        )


class AutoNickBuilder(TetherView):
    def __init__(self, ctx: commands.Context) -> None:
        super().__init__(timeout=MODAL_TIMEOUT)

        self.ctx = ctx

        self.state: dict[str, object] = {
            "target": None,
            "trigger": None,
            "role_id": None,
            "prefix": None,
            "suffix": None,
        }

    def _format_parts(
        self,
        prefix: str | None,
        suffix: str | None,
    ) -> tuple[str, str]:
        prefix = prefix or ""
        suffix = suffix or ""

        if prefix and not prefix.endswith(" "):
            prefix = f"{prefix} "

        if suffix and not suffix.startswith(" "):
            suffix = f" {suffix}"

        return prefix, suffix

    def preview(self) -> str:
        prefix, suffix = self._format_parts(
            self.state["prefix"],
            self.state["suffix"],
        )
        return f"{prefix}Username{suffix}"

    async def on_timeout(self) -> None:
        await self._disable_all()
        if self.message:
            with contextlib.suppress(discord.HTTPException):
                await self.message.edit(
                    content="Autonick setup expired.",
                    view=self,
                )

    async def interaction_check(
        self,
        interaction: discord.Interaction,
    ) -> bool:
        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message(
                "You cannot interact with this setup.",
                ephemeral=True,
            )
            return False
        return True

    def build_embed(self) -> discord.Embed:
        embed = request_embed(
            ctx=self.ctx,
            title="Autonick Setup Wizard",
        )

        embed.add_field(
            name="Target",
            value=str(self.state["target"] or "Not set"),
            inline=False,
        )

        embed.add_field(
            name="Trigger",
            value=str(self.state["trigger"] or "Not set"),
            inline=False,
        )

        role_display = "None"
        if self.state["role_id"]:
            role = self.ctx.guild.get_role(self.state["role_id"])
            role_display = role.name if role else "Deleted Role"

        embed.add_field(
            name="Role",
            value=role_display,
            inline=False,
        )

        embed.add_field(
            name="Prefix",
            value=f"`{self.state['prefix']}`" if self.state["prefix"] else "None",
            inline=False,
        )

        embed.add_field(
            name="Suffix",
            value=f"`{self.state['suffix']}`" if self.state["suffix"] else "None",
            inline=False,
        )

        embed.add_field(
            name="Preview",
            value=f"`{self.preview()}`",
            inline=False,
        )

        return embed

    @discord.ui.select(
        placeholder="Select target",
        options=[
            discord.SelectOption(label="User", value="user"),
            discord.SelectOption(label="Bot", value="bot"),
            discord.SelectOption(label="All", value="all"),
        ],
    )
    async def select_target(
        self,
        interaction: discord.Interaction,
        select: discord.ui.Select,
    ) -> None:
        self.state["target"] = select.values[0]
        await interaction.response.edit_message(
            embed=self.build_embed(),
            view=self,
        )

    @discord.ui.select(
        placeholder="Select trigger",
        options=[
            discord.SelectOption(label="Member Join", value="join"),
            discord.SelectOption(label="Role Added", value="role_add"),
            discord.SelectOption(label="Role Removed", value="role_remove"),
        ],
    )
    async def select_trigger(
        self,
        interaction: discord.Interaction,
        select: discord.ui.Select,
    ) -> None:
        self.state["trigger"] = select.values[0]
        await interaction.response.edit_message(
            embed=self.build_embed(),
            view=self,
        )

    @discord.ui.select(
        placeholder="Select role (only for role triggers)",
        min_values=1,
        max_values=1,
    )
    async def select_role(
        self,
        interaction: discord.Interaction,
        select: discord.ui.Select,
    ) -> None:
        self.state["role_id"] = int(select.values[0])
        await interaction.response.edit_message(
            embed=self.build_embed(),
            view=self,
        )

    @discord.ui.button(label="Set Prefix")
    async def set_prefix(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        await interaction.response.send_modal(PrefixModal(self))

    @discord.ui.button(label="Set Suffix")
    async def set_suffix(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        await interaction.response.send_modal(SuffixModal(self))

    @discord.ui.button(
        label="Confirm",
        style=discord.ButtonStyle.green,
    )
    async def confirm(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        if not self.state["target"] or not self.state["trigger"]:
            await interaction.response.send_message(
                "Incomplete configuration.",
                ephemeral=True,
            )
            return

        if self.state["trigger"] in ("role_add", "role_remove") and not self.state["role_id"]:
            await interaction.response.send_message(
                "Role required for this trigger.",
                ephemeral=True,
            )
            return

        prefix, suffix = self._format_parts(
            self.state["prefix"],
            self.state["suffix"],
        )

        if len(prefix) + len(suffix) >= 32:
            await interaction.response.send_message(
                "Prefix and suffix combined exceed nickname limit.",
                ephemeral=True,
            )
            return

        priority = calculate_priority(self.state["trigger"])

        config = build_autonick_config(
            target=self.state["target"],
            trigger=self.state["trigger"],
            role_id=self.state["role_id"],
            prefix=self.state["prefix"],
            suffix=self.state["suffix"],
            priority=priority,
        )

        success = await add_autonick_config(
            self.ctx.bot,
            self.ctx.guild.id,
            config,
        )

        if success:
            await record_audit(
                self.ctx.bot,
                self.ctx.guild.id,
                setting="autonick",
                action="created",
                detail=f"a nickname rule on {self.state['trigger']}",
                actor_id=interaction.user.id,
                actor_name=interaction.user.name,
                source="discord",
            )

        if not success:
            await interaction.response.send_message(
                "Rule could not be created.",
                ephemeral=True,
            )
            return

        await self._disable_all()

        await interaction.response.edit_message(
            content=f"Autonick rule created.\nPreview: `{self.preview()}`",
            view=self,
        )

        self.stop()

    @discord.ui.button(
        label="Cancel",
        style=discord.ButtonStyle.red,
    )
    async def cancel(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        await self._disable_all()

        await interaction.response.edit_message(
            content="Autonick setup cancelled.",
            view=self,
        )

        self.stop()
