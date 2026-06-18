from __future__ import annotations

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.logs import (
    LOG_TYPES,
    clear_log_config,
    get_log_config,
    remove_log_channel,
    set_log_channel,
)
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.base import TetherView

_TYPE_LABELS: dict[str, str] = {
    "message_delete": "Message Delete",
    "message_edit": "Message Edit",
    "member_join": "Member Join",
    "member_leave": "Member Leave",
    "member_ban": "Member Ban",
    "member_unban": "Member Unban",
    "member_kick": "Member Kick",
    "member_timeout": "Member Timeout",
    "nickname_change": "Nickname Change",
    "avatar_change": "Avatar Change",
    "username_change": "Username Change",
    "role_create": "Role Create",
    "role_delete": "Role Delete",
    "role_update": "Role Update",
    "channel_create": "Channel Create",
    "channel_delete": "Channel Delete",
    "channel_update": "Channel Update",
    "guild_update": "Server Update",
    "emoji_update": "Emoji Update",
    "voice_join": "Voice Join",
    "voice_leave": "Voice Leave",
    "voice_move": "Voice Move",
    "voice_server_mute": "Voice Server Mute",
    "voice_server_deafen": "Voice Server Deafen",
}

_CATEGORIES: dict[str, list[str]] = {
    "Messages": ["message_delete", "message_edit"],
    "Members": ["member_join", "member_leave", "member_ban", "member_unban", "member_kick", "member_timeout"],
    "Profiles": ["nickname_change", "avatar_change", "username_change"],
    "Roles": ["role_create", "role_delete", "role_update"],
    "Channels": ["channel_create", "channel_delete", "channel_update"],
    "Server": ["guild_update", "emoji_update"],
    "Voice": ["voice_join", "voice_leave", "voice_move", "voice_server_mute", "voice_server_deafen"],
}

_CATEGORY_OPTIONS = [
    discord.SelectOption(label=name, value=name)
    for name in _CATEGORIES
]


class _LogSetView(TetherView):
    def __init__(self, *, author_id: int, bot: commands.Bot, guild_id: int) -> None:
        """Initialize view."""
        super().__init__()
        self.author_id = author_id
        self.bot = bot
        self.guild_id = guild_id
        self.selected_types: list[str] = []
        self.selected_channel: discord.TextChannel | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """Restrict to command author."""
        return await self.owner_check(interaction, self.author_id)

    def _build_event_select(self, category: str) -> None:
        """Swap the event select options to match the chosen category."""
        types = _CATEGORIES.get(category, [])
        options = [
            discord.SelectOption(label=_TYPE_LABELS.get(t, t), value=t)
            for t in types
        ]
        self.event_select.options = options
        self.event_select.max_values = len(options)
        self.event_select.disabled = False

    @discord.ui.select(
        cls=discord.ui.Select,
        placeholder="1. Select a category...",
        min_values=1,
        max_values=1,
        options=_CATEGORY_OPTIONS,
        row=0,
    )
    async def category_select(
        self,
        interaction: discord.Interaction,
        select: discord.ui.Select,
    ) -> None:
        """Handle category selection — populate event select."""
        self._build_event_select(select.values[0])
        self.selected_types = []
        await interaction.response.edit_message(view=self)

    @discord.ui.select(
        cls=discord.ui.Select,
        placeholder="2. Select event(s)...",
        min_values=1,
        max_values=1,
        options=[discord.SelectOption(label="Select a category first", value="_")],
        disabled=True,
        row=1,
    )
    async def event_select(
        self,
        interaction: discord.Interaction,
        select: discord.ui.Select,
    ) -> None:
        """Handle event type selection."""
        self.selected_types = select.values
        await interaction.response.defer()

    @discord.ui.select(
        cls=discord.ui.ChannelSelect,
        placeholder="3. Select log channel...",
        min_values=1,
        max_values=1,
        channel_types=[discord.ChannelType.text],
        row=2,
    )
    async def channel_select(
        self,
        interaction: discord.Interaction,
        select: discord.ui.ChannelSelect,
    ) -> None:
        """Handle channel selection."""
        self.selected_channel = select.values[0]
        await interaction.response.defer()

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.success, row=3)
    async def confirm(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        """Save selected log types to the chosen channel."""
        if not self.selected_types:
            await interaction.response.send_message(
                f"{MESSAGE_EMOJIS.warning} Select at least one event type.",
                ephemeral=True,
            )
            return
        if self.selected_channel is None:
            await interaction.response.send_message(
                f"{MESSAGE_EMOJIS.warning} Select a channel.",
                ephemeral=True,
            )
            return

        channel = self.selected_channel
        if not isinstance(channel, discord.TextChannel):
            guild = interaction.guild
            if guild:
                resolved = guild.get_channel(channel.id)
                channel = resolved if isinstance(resolved, discord.TextChannel) else None  # type: ignore[assignment]

        if channel is None or not channel.permissions_for(interaction.guild.me).send_messages:  # type: ignore[union-attr]
            await interaction.response.send_message(
                f"{MESSAGE_EMOJIS.failed} Cannot send messages in that channel.",
                ephemeral=True,
            )
            return

        for log_type in self.selected_types:
            await set_log_channel(self.bot, self.guild_id, log_type, channel.id)

        labels = ", ".join(f"`{_TYPE_LABELS.get(t, t)}`" for t in self.selected_types)
        embed = request_embed(
            interaction,
            title=f"{MESSAGE_EMOJIS.success} Log Channels Set",
            description=f"{labels} will be sent to {channel.mention}.",
        )
        await self._disable_all()
        await interaction.response.edit_message(embed=embed, view=self)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger, row=3)
    async def cancel(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        """Cancel without saving."""
        await self._disable_all()
        await interaction.response.edit_message(view=self)
        self.stop()


class Log(commands.Cog):
    """Configure server-side logging channels."""

    def __init__(self, bot: commands.Bot) -> None:
        """Initialize cog."""
        self.bot = bot

    @commands.hybrid_group(
        name="log",
        invoke_without_command=True,
        description="Configure server logging channels",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_guild"])
    async def log(self, ctx: commands.Context) -> None:
        """Show log subcommands."""
        embed = request_embed(ctx=ctx, title="Log Commands")
        embed.add_field(name="Set", value="`log set` - interactive dropdown", inline=False)
        embed.add_field(name="Remove", value="`log remove <type>`", inline=False)
        embed.add_field(name="List", value="`log list`", inline=False)
        embed.add_field(name="Clear", value="`log clear`", inline=False)
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @log.command(name="set", description="Set log channels via dropdown")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 5)
    async def log_set(self, ctx: commands.Context) -> None:
        """Open interactive dropdowns to set log channels."""
        if ctx.guild is None:
            return

        view = _LogSetView(author_id=ctx.author.id, bot=self.bot, guild_id=ctx.guild.id)
        embed = request_embed(
            ctx=ctx,
            title="Set Log Channels",
            description="Pick a category, then select event(s) and a channel.",
        )
        await view.send(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @log.command(name="remove", description="Remove the channel for a log type")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 5)
    async def log_remove(
        self,
        ctx: commands.Context,
        log_type: str,
    ) -> None:
        """Unmap a log type."""
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        log_type = log_type.lower().strip()
        if log_type not in LOG_TYPES:
            valid = ", ".join(f"`{t}`" for t in sorted(LOG_TYPES))
            embed = request_embed(
                ctx=ctx,
                title="Invalid Log Type",
                description=f"{MESSAGE_EMOJIS.failed} `{log_type}` is not valid.\n\n**Valid types:**\n{valid}",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        cfg = await get_log_config(self.bot, ctx.guild.id)
        if log_type not in cfg:
            embed = request_embed(
                ctx=ctx,
                title="Not Configured",
                description=f"{MESSAGE_EMOJIS.warning} `{log_type}` has no log channel set.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        await remove_log_channel(self.bot, ctx.guild.id, log_type)

        label = _TYPE_LABELS.get(log_type, log_type)
        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} Log Channel Removed",
            description=f"**{label}** logs are now disabled.",
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @log.command(name="list", description="Show all configured log channels")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 5)
    async def log_list(self, ctx: commands.Context) -> None:
        """List configured log channels."""
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        cfg = await get_log_config(self.bot, ctx.guild.id)

        lines: list[str] = []
        for cat_name, types in _CATEGORIES.items():
            lines.append(f"**{cat_name}**")
            for log_type in types:
                label = _TYPE_LABELS.get(log_type, log_type)
                channel_id = cfg.get(log_type)
                if channel_id:
                    channel = ctx.guild.get_channel(channel_id)
                    value = channel.mention if channel else f"`Unknown ({channel_id})`"
                else:
                    value = "`Not Set`"
                lines.append(f"{label}: {value}")
            lines.append("")

        embed = request_embed(
            ctx=ctx,
            title="Log Configuration",
            description="\n".join(lines).strip(),
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @log.command(name="clear", description="Remove all configured log channels")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 30)
    async def log_clear(self, ctx: commands.Context) -> None:
        """Clear all log config."""
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        cfg = await get_log_config(self.bot, ctx.guild.id)
        if not cfg:
            embed = request_embed(
                ctx=ctx,
                title="Nothing to Clear",
                description=f"{MESSAGE_EMOJIS.warning} No log channels are configured.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        await clear_log_config(self.bot, ctx.guild.id)

        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} Logs Cleared",
            description=f"All `{len(cfg)}` log channel(s) removed.",
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    """Load the Log cog."""
    await bot.add_cog(Log(bot))
