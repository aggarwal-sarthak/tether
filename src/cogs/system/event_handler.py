from __future__ import annotations

import time
import traceback

import discord
from discord import app_commands
from discord.ext import commands

from src.config.env import VOTE_URL
from src.constants.channels import LOG_CHANNELS
from src.constants.colors import ERROR_COLOR, SUCCESS_COLOR
from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.vote import VoteRequired
from src.core.embed.base import base_embed
from src.core.embed.factory import request_embed
from src.core.utils.guild import fetch_guild_owner

FIELD_LIMIT = 1024
DESCRIPTION_LIMIT = 4096


def clamp(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


async def _get_permanent_invite(guild: discord.Guild) -> discord.Invite | None:
    try:
        for invite in await guild.invites():
            if invite.max_age == 0 and invite.max_uses == 0:
                return invite
    except discord.Forbidden:
        pass

    channel = guild.system_channel or next(
        (c for c in guild.text_channels if c.permissions_for(guild.me).create_instant_invite),
        None,
    )
    if channel is None:
        return None

    try:
        return await channel.create_invite(
            max_age=0,
            max_uses=0,
            unique=False,
            reason="Auto-generated on guild join",
        )
    except discord.Forbidden:
        return None


def _vote_required_embed() -> tuple[discord.Embed, discord.ui.View]:
    embed = discord.Embed(
        title="Vote Required",
        description=(
            "This command is only available to voters.\n\n"
            "Vote on **Top.gg** to unlock it. Votes stay active for **12 hours**."
        ),
        color=discord.Color.orange(),
    )
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label="Vote on Top.gg", url=VOTE_URL, style=discord.ButtonStyle.link))
    return embed, view


async def _send_vote_required(ctx: commands.Context) -> None:
    embed, view = _vote_required_embed()
    await ctx.reply(embed=embed, view=view)


async def _reply_interaction(interaction: discord.Interaction, content: str) -> None:
    if interaction.response.is_done():
        await interaction.followup.send(content=content, ephemeral=True)
    else:
        await interaction.response.send_message(content=content, ephemeral=True)


async def _send_vote_required_interaction(interaction: discord.Interaction) -> None:
    embed, view = _vote_required_embed()
    if interaction.response.is_done():
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    else:
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class ErrorHandler(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _get_log_channel(self, channel_id: int) -> discord.TextChannel | None:
        channel = self.bot.get_channel(channel_id)
        if isinstance(channel, discord.TextChannel):
            return channel

        try:
            fetched = await self.bot.fetch_channel(channel_id)
        except (discord.NotFound, discord.Forbidden):
            return None

        return fetched if isinstance(fetched, discord.TextChannel) else None

    @commands.Cog.listener()
    async def on_command_error(
        self,
        ctx: commands.Context,
        error: commands.CommandError,
    ) -> None:
        if isinstance(error, commands.CommandNotFound):
            return

        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.reply(f"{MESSAGE_EMOJIS.failed} | Missing required argument: `{error.param.name}`.")
            return

        if isinstance(error, commands.TooManyArguments):
            return

        if isinstance(error, commands.BadArgument):
            return

        if isinstance(error, VoteRequired):
            await _send_vote_required(ctx)
            return

        if isinstance(error, commands.CommandOnCooldown):
            available_at = int(time.time() + error.retry_after)

            embed = request_embed(
                ctx=ctx,
                title="Cooldown",
                description=f"This command is on cooldown.\n\n**Available:** <t:{available_at}:R>",
            )
            await ctx.reply(embed=embed, delete_after=10)
            return

        if isinstance(
            error,
            (commands.MissingPermissions, commands.BotMissingPermissions),
        ):
            permission_type = "Bot" if isinstance(error, commands.BotMissingPermissions) else "You"
            missing = ", ".join(error.missing_permissions)

            await ctx.reply(f"{MESSAGE_EMOJIS.failed} | {permission_type} lack `{missing}` permission(s).")
            return

        if isinstance(error, commands.CheckFailure):
            await ctx.reply(f"{MESSAGE_EMOJIS.failed} | The command is disabled or you do not have permission to use it.")
            return

        if isinstance(error, commands.CommandInvokeError):
            original = error.original

            if isinstance(original, discord.Forbidden):
                await ctx.reply(f"{MESSAGE_EMOJIS.failed} | I do not have permission to perform this action.")
                return
        else:
            original = error

        log_channel_id = LOG_CHANNELS.ERROR_LOGS
        if not isinstance(log_channel_id, int):
            raise error

        log_channel = await self._get_log_channel(log_channel_id)
        if not log_channel:
            raise error

        tb = "".join(
            traceback.format_exception(
                type(original),
                original,
                original.__traceback__,
            )
        )

        description = (
            f"**Command:** `{ctx.command}`\n"
            f"**User:** {ctx.author} . `{ctx.author.id}`\n"
            f"**Guild:** {ctx.guild.name if ctx.guild else 'DM'}"
            f"{f' . `{ctx.guild.id}`' if ctx.guild else ''}\n"
            f"**Channel:** {ctx.channel if ctx.guild else 'DM'}"
            f"{f' . `{ctx.channel.id}`' if ctx.guild else ''}"
        )

        embed = request_embed(
            ctx=ctx,
            title="Unhandled Command Error",
            description=clamp(
                f"{description}\n\n```py\n{tb}\n```",
                DESCRIPTION_LIMIT,
            ),
        )

        try:
            await log_channel.send(embed=embed)
        except discord.HTTPException:
            pass

        raise error

    @commands.Cog.listener()
    async def on_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:
        cause = getattr(error, "__cause__", None) or getattr(error, "original", None)

        if isinstance(error, VoteRequired) or isinstance(cause, VoteRequired):
            await _send_vote_required_interaction(interaction)
            return

        if isinstance(cause, commands.HybridCommandError):
            cause = getattr(cause, "original", cause)

        if isinstance(cause, (commands.MissingPermissions, commands.BotMissingPermissions)):
            perm_type = "Bot" if isinstance(cause, commands.BotMissingPermissions) else "You"
            missing = ", ".join(cause.missing_permissions)
            await _reply_interaction(interaction, f"{MESSAGE_EMOJIS.failed} | {perm_type} lack `{missing}` permission(s).")
            return

        if isinstance(error, app_commands.CheckFailure) or isinstance(cause, (commands.CheckFailure, app_commands.CheckFailure)):
            await _reply_interaction(interaction, f"{MESSAGE_EMOJIS.failed} | The command is disabled or you do not have permission to use it.")
            return

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild) -> None:
        owner = await fetch_guild_owner(self.bot, guild)

        owner_value = f"{owner} . `{guild.owner_id}`" if owner is not None else f"`{guild.owner_id}`"
        created_at = int(guild.created_at.timestamp())

        invite = await _get_permanent_invite(guild)
        invite_value = invite.url if invite else "No invite available"

        embed = base_embed(
            title="Joined Server",
            description=invite_value,
            color=SUCCESS_COLOR,
        )

        embed.add_field(name="Server", value=guild.name, inline=False)
        embed.add_field(name="Guild ID", value=f"`{guild.id}`", inline=True)
        embed.add_field(name="Owner", value=owner_value, inline=True)
        embed.add_field(name="Members", value=f"`{guild.member_count}`", inline=True)
        embed.add_field(name="Created", value=f"<t:{created_at}:F>", inline=True)

        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        log_channel_id = LOG_CHANNELS.JOIN_LOGS
        if isinstance(log_channel_id, int):
            log_channel = await self._get_log_channel(log_channel_id)
            if log_channel:
                await log_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild) -> None:
        owner = await fetch_guild_owner(self.bot, guild)

        owner_value = f"{owner} . `{guild.owner_id}`" if owner is not None else f"`{guild.owner_id}`"

        embed = base_embed(
            title="Left Server",
            color=ERROR_COLOR,
        )

        embed.add_field(name="Server", value=guild.name, inline=False)
        embed.add_field(name="Guild ID", value=f"`{guild.id}`", inline=True)
        embed.add_field(name="Owner", value=owner_value, inline=True)
        embed.add_field(name="Members", value=f"`{guild.member_count}`", inline=True)

        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        log_channel_id = LOG_CHANNELS.LEAVE_LOGS
        if isinstance(log_channel_id, int):
            log_channel = await self._get_log_channel(log_channel_id)
            if log_channel:
                await log_channel.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ErrorHandler(bot))
