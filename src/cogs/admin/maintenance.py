from __future__ import annotations

import contextlib
import time

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.cancel_button import CancelProgressView
from src.core.views.three_button import ThreeButtonView

_CHAT_NAME = "maintenance-chat"
_VC_NAME = "maintenance-vc"

_EVERYONE_ALLOW_TEXT = discord.PermissionOverwrite(
    view_channel=True,
    send_messages=True,
    read_message_history=True,
    add_reactions=True,
    attach_files=True,
    embed_links=True,
)

_EVERYONE_ALLOW_VOICE = discord.PermissionOverwrite(
    view_channel=True,
    connect=True,
    speak=True,
    stream=True,
    use_voice_activation=True,
)


def _progress_bar(current: int, total: int, width: int = 20) -> str:
    if total == 0:
        return f"[{'█' * width}] 100%"
    ratio = current / total
    filled = int(width * ratio)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{bar}] {int(ratio * 100)}%"


async def _create_maintenance_channels(
    guild: discord.Guild,
    everyone: discord.Role,
) -> None:
    with contextlib.suppress(discord.HTTPException):
        await guild.create_text_channel(
            name=_CHAT_NAME,
            position=0,
            overwrites={everyone: _EVERYONE_ALLOW_TEXT},
            reason="Maintenance mode enabled",
        )
    with contextlib.suppress(discord.HTTPException):
        await guild.create_voice_channel(
            name=_VC_NAME,
            position=0,
            overwrites={everyone: _EVERYONE_ALLOW_VOICE},
            reason="Maintenance mode enabled",
        )


async def _delete_maintenance_channels(guild: discord.Guild) -> None:
    for channel in list(guild.channels):
        if channel.name in (_CHAT_NAME, _VC_NAME):
            with contextlib.suppress(discord.HTTPException):
                await channel.delete(reason="Maintenance mode disabled")


async def _apply_channel_overwrite(
    channel: discord.abc.GuildChannel,
    everyone: discord.Role,
    *,
    enabling: bool,
) -> None:
    with contextlib.suppress(discord.HTTPException):
        await channel.edit(overwrites={})
        await channel.set_permissions(
            everyone,
            view_channel=not enabling,
            reason=f"Hard maintenance mode {'ON' if enabling else 'OFF'}",
        )


_UPDATE_INTERVAL = 10


async def _run_maintenance_loop(
    channels: list[discord.abc.GuildChannel],
    everyone: discord.Role,
    *,
    enabling: bool,
    progress_embed: discord.Embed,
    progress_view: CancelProgressView,
) -> bool:
    total = len(channels)
    alpha = 0.2
    avg_per_channel: float | None = None
    last_channel_time = time.monotonic()
    last_update = last_channel_time

    for processed, channel in enumerate(channels, start=1):
        if progress_view.cancelled:
            progress_embed.title = "Maintenance Cancelled"
            progress_embed.color = discord.Color.red()
            progress_embed.description = (
                _progress_bar(processed - 1, total)
                + f"\n{MESSAGE_EMOJIS.failed} Operation cancelled mid-way."
            )
            await progress_view.message.edit(embed=progress_embed, view=None)
            return False

        await _apply_channel_overwrite(channel, everyone, enabling=enabling)

        now = time.monotonic()
        delta = now - last_channel_time
        last_channel_time = now

        avg_per_channel = (
            delta if avg_per_channel is None
            else alpha * delta + (1 - alpha) * avg_per_channel
        )

        if now - last_update >= _UPDATE_INTERVAL or processed == total:
            remaining = total - processed
            eta_seconds = int((avg_per_channel or 0) * remaining)
            minutes, seconds = divmod(eta_seconds, 60)
            progress_embed.description = (
                _progress_bar(processed, total)
                + f"\nETA: {minutes}m {seconds}s"
            )
            await progress_view.message.edit(embed=progress_embed)
            last_update = now

    return True


class Maintenance(commands.Cog):
    """Maintenance mode cog."""

    def __init__(self, bot: commands.Bot) -> None:
        """Initialize cog."""
        self.bot = bot

    @commands.hybrid_command(
        name="maintenance",
        aliases=["mm", "mmode"],
        description="Enable or disable hard maintenance mode",
        ignore_extra=False,
    )
    @require_permissions(author=["administrator"], bot=["manage_channels"])
    @hybrid_cooldown(1, 300)
    async def maintenance(
        self,
        ctx: commands.Context,
    ) -> None:
        """Enable or disable hard maintenance mode."""
        await defer_interaction(ctx)

        if ctx.guild is None:
            embed = request_embed(
                ctx=ctx,
                title="Server Only",
                description=f"{MESSAGE_EMOJIS.failed} This command can only be used in a server.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        guild = ctx.guild
        everyone = guild.default_role

        prompt_embed = request_embed(
            ctx=ctx,
            title="Hard Maintenance Mode",
            description=(
                f"**{MESSAGE_EMOJIS.success} Enable**\n"
                f"- Hides all channels from `@everyone`\n"
                f"- Creates `#{_CHAT_NAME}` and `{_VC_NAME}` at the top\n"
                f"- Both channels remain visible and usable by everyone\n\n"
                f"**{MESSAGE_EMOJIS.warning} Disable**\n"
                f"- Removes all channel overwrites\n"
                f"- Deletes `#{_CHAT_NAME}` and `{_VC_NAME}`\n"
                f"- Restores channel visibility for `@everyone`\n\n"
                f"**{MESSAGE_EMOJIS.failed} Abort**\n"
                f"- Cancel without making any changes"
            ),
        )

        view = ThreeButtonView(
            author_id=ctx.author.id,
            primary="Enable",
            secondary="Disable",
            cancel="Abort",
        ).start()

        prompt_msg = await send_msg(ctx, embed=prompt_embed, view=view)
        view.message = await ctx.interaction.original_response() if ctx.interaction else prompt_msg
        await view.wait()

        if view.value is None or view.value == "cancel":
            cancelled_embed = request_embed(
                ctx=ctx,
                title="Maintenance Cancelled",
                description=f"{MESSAGE_EMOJIS.failed} No changes were made.",
            )
            cancelled_embed.color = discord.Color.red()
            await view.message.edit(embed=cancelled_embed, view=None)
            return

        enabling = view.value == "primary"
        channels = [ch for ch in guild.channels if ch.name not in (_CHAT_NAME, _VC_NAME)]
        total = len(channels)

        progress_view = CancelProgressView(timeout=None)
        progress_embed = request_embed(
            ctx=ctx,
            title=f"Maintenance Mode: {'ON' if enabling else 'OFF'}",
            description=_progress_bar(0, total) + "\nETA: calculating...",
        )

        progress_msg = await send_msg(ctx, embed=progress_embed, view=progress_view)
        progress_view.message = (
            await ctx.interaction.original_response() if ctx.interaction else progress_msg
        )

        if enabling:
            await _create_maintenance_channels(guild, everyone)

        completed = await _run_maintenance_loop(
            channels,
            everyone,
            enabling=enabling,
            progress_embed=progress_embed,
            progress_view=progress_view,
        )
        if not completed:
            return

        if not enabling:
            await _delete_maintenance_channels(guild)

        final_state = "Enabled" if enabling else "Disabled"
        status_emoji = MESSAGE_EMOJIS.success if enabling else MESSAGE_EMOJIS.warning
        summary = (
            f"`#{_CHAT_NAME}` and `{_VC_NAME}` created at the top.\nAll other channels are now hidden."
            if enabling else
            "All channels restored. Maintenance channels deleted."
        )

        progress_embed.title = f"{status_emoji} Maintenance {final_state}"
        progress_embed.description = _progress_bar(total, total) + f"\n\n{summary}"
        progress_embed.color = discord.Color.green() if enabling else discord.Color.blurple()
        await progress_view.message.edit(embed=progress_embed, view=None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Maintenance(bot))
