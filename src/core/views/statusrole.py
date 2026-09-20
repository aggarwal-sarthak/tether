from __future__ import annotations

import asyncio
import contextlib
import re

import discord
from discord.ext import commands

from src.core.embed.factory import request_embed
from src.core.storage.statusrole import save_statusrole_config
from src.core.views.base import TetherView
from src.core.storage.audit import record_audit

ROLE_ID_PATTERN = re.compile(r"<@&(\d+)>|(\d+)")
CHANNEL_ID_PATTERN = re.compile(r"<#(\d+)>|(\d+)")


def _role_from_text(guild: discord.Guild, content: str) -> discord.Role | None:
    match = ROLE_ID_PATTERN.fullmatch(content.strip())
    if not match:
        return None
    role_id = int(match.group(1) or match.group(2))
    return guild.get_role(role_id)


def _channel_from_text(guild: discord.Guild, content: str) -> discord.TextChannel | None:
    match = CHANNEL_ID_PATTERN.fullmatch(content.strip())
    if not match:
        return None
    channel_id = int(match.group(1) or match.group(2))
    channel = guild.get_channel(channel_id)
    return channel if isinstance(channel, discord.TextChannel) else None


class RoleSelect(discord.ui.Select):
    def __init__(self, roles: list[discord.Role]) -> None:
        options = [discord.SelectOption(label=role.name, value=str(role.id)) for role in roles[:25]]
        super().__init__(
            placeholder="Select the role to assign...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return

        view = self.view
        if not isinstance(view, SetupView):
            return

        view.selected_role_id = int(self.values[0])
        view.role_picked.set()

        role = interaction.guild.get_role(view.selected_role_id)
        embed = request_embed(
            ctx=view.ctx,
            title="Step 2 / 3 - Condition",
            description=f"Role set to {role.mention if role else 'Unknown'}.\n\nHow should the bot validate a member's status?",
        )
        await interaction.response.edit_message(embed=embed, view=ConditionPickerView(view))


class ConditionPickerView(TetherView):
    def __init__(self, setup_view: SetupView) -> None:
        super().__init__(timeout=120)
        self._setup_view = setup_view

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self._setup_view.ctx.author.id:
            await interaction.response.send_message("This setup is not for you.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Custom Text", style=discord.ButtonStyle.primary)
    async def custom_text(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        await interaction.response.send_modal(ConditionModal(self._setup_view))

    @discord.ui.button(label="Invite Link", style=discord.ButtonStyle.secondary)
    async def invite_link(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        self._setup_view.condition_text = None
        await self._setup_view.advance_to_step3(interaction)


class ChannelSelect(discord.ui.ChannelSelect):
    def __init__(self) -> None:
        super().__init__(
            placeholder="Select a log channel (optional)...",
            min_values=0,
            max_values=1,
            channel_types=[discord.ChannelType.text],
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if not isinstance(view, SetupView):
            return

        view.selected_channel_id = self.values[0].id if self.values else None
        view.channel_picked.set()
        await view.finish(interaction)


class ConditionModal(discord.ui.Modal, title="Status Condition"):
    custom_text: discord.ui.TextInput = discord.ui.TextInput(
        label="Custom text to match (optional)",
        placeholder="e.g. discord.gg/myguild - leave blank to use server invites",
        required=False,
        max_length=200,
    )

    def __init__(self, view: SetupView) -> None:
        super().__init__()
        self._view = view

    async def on_submit(self, interaction: discord.Interaction) -> None:
        self._view.condition_text = self.custom_text.value.strip() or None
        self._view.message = await interaction.original_response()
        await self._view.advance_to_step3(interaction)


class SetupView(TetherView):
    def __init__(self, cog: commands.Cog, ctx: commands.Context) -> None:
        super().__init__(timeout=120)
        self.cog = cog
        self.ctx = ctx
        self.message: discord.Message | None = None

        self.selected_role_id: int | None = None
        self.selected_channel_id: int | None = None
        self.condition_text: str | None = None

        self.role_picked: asyncio.Event = asyncio.Event()
        self.channel_picked: asyncio.Event = asyncio.Event()

        guild = ctx.guild
        if guild is None or guild.me is None:
            return

        assignable = [role for role in reversed(guild.roles) if not role.is_default() and role < guild.me.top_role]
        self.add_item(RoleSelect(assignable))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message("This setup is not for you.", ephemeral=True)
            return False
        return True

    async def wait_for_role_message(self) -> None:
        guild = self.ctx.guild
        channel = self.ctx.channel
        if guild is None or not isinstance(channel, discord.TextChannel):
            return

        def check(message: discord.Message) -> bool:
            return (
                message.author.id == self.ctx.author.id
                and message.channel.id == channel.id
                and not self.role_picked.is_set()
            )

        try:
            while not self.role_picked.is_set():
                message = await self.cog.bot.wait_for("message", check=check, timeout=120)

                if self.role_picked.is_set():
                    return

                role = _role_from_text(guild, message.content)
                if role is None or role.is_default() or guild.me is None or role >= guild.me.top_role:
                    await message.reply(
                        embed=request_embed(
                            ctx=self.ctx,
                            title="Invalid Role",
                            description="Couldn't find that role, or it's above my highest role.\nSend a valid role ID or mention and try again.",
                        ),
                        delete_after=6,
                    )
                    with contextlib.suppress(discord.Forbidden):
                        await message.delete()
                    continue

                self.role_picked.set()
                self.selected_role_id = role.id

                with contextlib.suppress(discord.Forbidden):
                    await message.delete()

                picker_embed = request_embed(
                    ctx=self.ctx,
                    title="Step 2 / 3 - Condition",
                    description=f"Role set to {role.mention}.\n\nHow should the bot validate a member's status?",
                )
                if self.message:
                    await self.message.edit(embed=picker_embed, view=ConditionPickerView(self))
                return
        except asyncio.TimeoutError:
            return

    async def advance_to_step3(self, interaction: discord.Interaction) -> None:
        self.clear_items()
        self.add_item(ChannelSelect())

        embed = request_embed(
            ctx=self.ctx,
            title="Step 3 / 3 - Log Channel",
            description=(
                "Pick a log channel from the dropdown below.\n"
                "Role add/remove events will be posted there.\n\n"
                "If your channel isn't listed, type its ID or mention in this channel instead."
            ),
        )

        await interaction.response.defer()
        self.channel_picked.clear()

        if self.message:
            await self.message.edit(embed=embed, view=self)

        self.cog.bot.loop.create_task(self.wait_for_channel_message())

    async def wait_for_channel_message(self) -> None:
        guild = self.ctx.guild
        channel = self.ctx.channel
        if guild is None or not isinstance(channel, discord.TextChannel):
            return

        def check(message: discord.Message) -> bool:
            return (
                message.author.id == self.ctx.author.id
                and message.channel.id == channel.id
                and not self.channel_picked.is_set()
            )

        try:
            while not self.channel_picked.is_set():
                message = await self.cog.bot.wait_for("message", check=check, timeout=120)

                if self.channel_picked.is_set():
                    return

                parsed_channel = _channel_from_text(guild, message.content)
                if parsed_channel is None:
                    await message.reply(
                        embed=request_embed(
                            ctx=self.ctx,
                            title="Invalid Channel",
                            description="Couldn't find that text channel.\nSend a valid channel ID or mention and try again.",
                        ),
                        delete_after=6,
                    )
                    with contextlib.suppress(discord.Forbidden):
                        await message.delete()
                    continue

                self.channel_picked.set()
                self.selected_channel_id = parsed_channel.id

                with contextlib.suppress(discord.Forbidden):
                    await message.delete()

                await self.persist_and_close()
                return
        except asyncio.TimeoutError:
            return

    def build_config(self) -> dict:
        return {
            "enabled": True,
            "role_id": self.selected_role_id,
            "log_channel_id": self.selected_channel_id,
            "condition": {
                "type": "text" if self.condition_text else "invite",
                "value": self.condition_text,
            },
        }

    async def save_config(self, config: dict) -> None:
        if self.ctx.guild is None:
            return
        await save_statusrole_config(self.cog.bot, self.ctx.guild.id, config)
        await self.cog.update_cache(self.ctx.guild.id, config)
        role = self.ctx.guild.get_role(config['role_id'])
        await record_audit(
            self.cog.bot,
            self.ctx.guild.id,
            setting="statusrole",
            action="set the status role to",
            detail=f"@{role.name}" if role else "a role",
            actor_id=self.ctx.author.id,
            actor_name=self.ctx.author.name,
            source="discord",
        )

    def success_embed(self, config: dict) -> discord.Embed:
        guild = self.ctx.guild
        role = guild.get_role(config["role_id"]) if guild else None
        log_channel = guild.get_channel(config["log_channel_id"]) if guild and config.get("log_channel_id") else None
        condition_display = f"`{self.condition_text}`" if self.condition_text else "Valid server invite link"

        embed = request_embed(ctx=self.ctx, title="Status Role Configured")
        embed.add_field(name="Role", value=role.mention if role else "Unknown", inline=True)
        embed.add_field(name="Condition", value=condition_display, inline=True)
        embed.add_field(name="Log Channel", value=log_channel.mention if log_channel else "None", inline=True)
        return embed

    async def persist_and_close(self) -> None:
        config = self.build_config()
        await self.save_config(config)
        self.stop()
        if self.message:
            await self.message.edit(embed=self.success_embed(config), view=None)

    async def finish(self, interaction: discord.Interaction) -> None:
        config = self.build_config()
        await self.save_config(config)
        self.stop()
        await interaction.response.edit_message(embed=self.success_embed(config), view=None)
