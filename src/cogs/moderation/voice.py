from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import Iterable

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.moderation import voice_deafen_action, voice_mute_action
from src.core.utils.send import defer_interaction, send_msg

log = logging.getLogger(__name__)

_FAILSAFE_TIMEOUT = 60


class Voice(commands.Cog):

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._previous_channel: dict[int, int] = {}
        self._ctx: dict[int, commands.Context] = {}
        self._timeouts: dict[int, asyncio.Task] = {}

    @commands.hybrid_group(
        name="voice",
        aliases=["v"],
        invoke_without_command=True,
        description="Voice channel moderation",
        ignore_extra=False,
    )
    @require_permissions(author=["move_members"])
    async def voice(self, ctx: commands.Context) -> None:
        embed = request_embed(ctx=ctx, title="Voice Commands")
        embed.add_field(name="Mute", value="`voice mute <members...>`", inline=False)
        embed.add_field(name="Unmute", value="`voice unmute <members...>`", inline=False)
        embed.add_field(name="Kick", value="`voice kick <member>`", inline=False)
        embed.add_field(name="Move", value="`voice move [members...]`", inline=False)
        await send_msg(ctx, embed=embed)


    async def _resolve_voice_targets(
        self,
        ctx: commands.Context,
        args: list[str],
    ) -> list[discord.Member] | None:
        if args and args[0].lower() == "all":
            if ctx.author.voice is None or ctx.author.voice.channel is None:
                await send_msg(
                    ctx,
                    embed=request_embed(
                        ctx=ctx,
                        title="Not in Voice",
                        description=f"{MESSAGE_EMOJIS.failed} You must be in a voice channel to use `all`.",
                    ),
                    ephemeral=True,
                )
                return None
            return [m for m in ctx.author.voice.channel.members if not m.bot and m.id != ctx.author.id]
        converter = commands.MemberConverter()
        results = await asyncio.gather(
            *(converter.convert(ctx, arg) for arg in args),
            return_exceptions=True,
        )
        return [m for m in results if isinstance(m, discord.Member)]

    @voice.command(name="mute", description="Server mute members in voice (use 'all' to mute everyone in your VC)")
    @require_permissions(author=["mute_members"], bot=["mute_members"])
    @hybrid_cooldown(1, 10)
    async def voice_mute(
        self,
        ctx: commands.Context,
        members: commands.Greedy[str],
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)
        if ctx.guild is None:
            return
        targets = await self._resolve_voice_targets(ctx, list(members))
        if targets is None:
            return
        await voice_mute_action(ctx, targets, mute=True, reason=reason)

    @voice.command(name="unmute", description="Remove server mute from members in voice (use 'all' to unmute everyone in your VC)")
    @require_permissions(author=["mute_members"], bot=["mute_members"])
    @hybrid_cooldown(1, 10)
    async def voice_unmute(
        self,
        ctx: commands.Context,
        members: commands.Greedy[str],
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)
        if ctx.guild is None:
            return
        targets = await self._resolve_voice_targets(ctx, list(members))
        if targets is None:
            return
        await voice_mute_action(ctx, targets, mute=False, reason=reason)


    @voice.command(name="deafen", description="Server deafen members in voice (use 'all' to deafen everyone in your VC)")
    @require_permissions(author=["deafen_members"], bot=["deafen_members"])
    @hybrid_cooldown(1, 10)
    async def voice_deafen(
        self,
        ctx: commands.Context,
        members: commands.Greedy[str],
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)
        if ctx.guild is None:
            return
        targets = await self._resolve_voice_targets(ctx, list(members))
        if targets is None:
            return
        await voice_deafen_action(ctx, targets, deafen=True, reason=reason)

    @voice.command(name="undeafen", description="Remove server deafen from members in voice (use 'all' to undeafen everyone in your VC)")
    @require_permissions(author=["deafen_members"], bot=["deafen_members"])
    @hybrid_cooldown(1, 10)
    async def voice_undeafen(
        self,
        ctx: commands.Context,
        members: commands.Greedy[str],
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)
        if ctx.guild is None:
            return
        targets = await self._resolve_voice_targets(ctx, list(members))
        if targets is None:
            return
        await voice_deafen_action(ctx, targets, deafen=False, reason=reason)

    @voice.command(name="kick", description="Disconnect a member from their voice channel")
    @require_permissions(author=["move_members"], bot=["move_members"])
    @hybrid_cooldown(1, 10)
    async def voice_kick(
        self,
        ctx: commands.Context,
        member: discord.Member,
    ) -> None:
        await defer_interaction(ctx)

        if member.voice is None or member.voice.channel is None:
            await send_msg(
                ctx,
                embed=request_embed(
                    ctx=ctx,
                    title="Not in Voice",
                    description=f"{MESSAGE_EMOJIS.failed} That member is not connected to a voice channel.",
                ),
                ephemeral=True,
            )
            return

        channel = member.voice.channel
        await member.move_to(None)

        embed = request_embed(ctx=ctx, title=f"{MESSAGE_EMOJIS.success} Voice Kick")
        embed.add_field(name="Member", value=member.mention, inline=True)
        embed.add_field(name="Channel", value=channel.name, inline=True)
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


    @voice.command(
        name="move",
        description="Move members by dragging the bot or directly mention members",
    )
    @require_permissions(
        author=["move_members"],
        bot=["connect", "move_members", "mute_members", "deafen_members"],
    )
    @hybrid_cooldown(1, 30)
    async def voice_move(
        self,
        ctx: commands.Context,
        members: commands.Greedy[discord.Member] = (),
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        if members:
            await self._direct_move(ctx, members)
            return

        await self._drag_mode(ctx)

    async def _direct_move(
        self,
        ctx: commands.Context,
        members: Iterable[discord.Member],
    ) -> None:
        if ctx.author.voice is None or ctx.author.voice.channel is None:
            embed = request_embed(
                ctx=ctx,
                title="Not in Voice",
                description=f"{MESSAGE_EMOJIS.failed} You must be connected to a voice channel.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        target_channel = ctx.author.voice.channel

        results = await asyncio.gather(
            *(member.move_to(target_channel) for member in members if not member.bot),
            return_exceptions=True,
        )
        moved = sum(1 for r in results if r is None)

        embed = request_embed(ctx=ctx, title="Voice Move Executed")
        embed.add_field(name="Target Channel", value=target_channel.mention, inline=False)
        embed.add_field(name="Members Moved", value=str(moved), inline=False)
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    async def _drag_mode(self, ctx: commands.Context) -> None:
        guild_id = ctx.guild.id

        if guild_id in self._previous_channel:
            embed = request_embed(
                ctx=ctx,
                title="Already Active",
                description=f"{MESSAGE_EMOJIS.warning} Voice move is already active in this server.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        if ctx.author.voice is None or ctx.author.voice.channel is None:
            embed = request_embed(
                ctx=ctx,
                title="Not in Voice",
                description=f"{MESSAGE_EMOJIS.failed} You must be connected to a voice channel.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        if ctx.guild.voice_client:
            await ctx.guild.voice_client.disconnect(force=True)

        channel = ctx.author.voice.channel
        try:
            await channel.connect()
        except (discord.ClientException, asyncio.TimeoutError):
            embed = request_embed(
                ctx=ctx,
                title="Connection Failed",
                description=f"{MESSAGE_EMOJIS.failed} Failed to join the voice channel.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return
        except Exception as exc:
            log.exception("Unexpected error joining voice channel: %s", exc)
            embed = request_embed(
                ctx=ctx,
                title="Unexpected Error",
                description=f"{MESSAGE_EMOJIS.failed} An error occurred while joining the voice channel.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        bot_member = ctx.guild.me
        if bot_member:
            with contextlib.suppress(discord.Forbidden, discord.HTTPException):
                await bot_member.edit(mute=True, deafen=True)

        self._ctx[guild_id] = ctx
        self._previous_channel[guild_id] = channel.id
        self._timeouts[guild_id] = asyncio.create_task(self._failsafe_timeout(guild_id))

        embed = request_embed(
            ctx=ctx,
            title="Voice Move Active",
            description=f"{MESSAGE_EMOJIS.success} Joined your voice channel. Move me to another channel to mass-move all members.",
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    def _cleanup_guild(self, guild_id: int) -> commands.Context | None:
        self._previous_channel.pop(guild_id, None)
        timeout_task = self._timeouts.pop(guild_id, None)
        if timeout_task:
            timeout_task.cancel()
        return self._ctx.pop(guild_id, None)

    async def _failsafe_timeout(self, guild_id: int) -> None:
        await asyncio.sleep(_FAILSAFE_TIMEOUT)

        if guild_id not in self._previous_channel:
            return

        guild = self.bot.get_guild(guild_id)
        if guild and guild.voice_client:
            await guild.voice_client.disconnect(force=True)

        self._cleanup_guild(guild_id)

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        if not self.bot.user or member.id != self.bot.user.id:
            return

        guild = member.guild
        if guild is None:
            return

        guild_id = guild.id

        if guild_id not in self._previous_channel:
            return

        if before.channel is None:
            return

        if after.channel is None:
            self._cleanup_guild(guild_id)
            return

        if before.channel.id == after.channel.id:
            return

        source = before.channel
        target = after.channel

        ctx = self._cleanup_guild(guild_id)

        results = await asyncio.gather(
            *(user.move_to(target) for user in source.members if not user.bot),
            return_exceptions=True,
        )
        moved = sum(1 for r in results if r is None)

        if ctx:
            embed = request_embed(ctx=ctx, title="Voice Channel Mass Move")
            embed.add_field(name="From", value=source.mention, inline=True)
            embed.add_field(name="To", value=target.mention, inline=True)
            embed.add_field(name="Members Moved", value=str(moved), inline=False)

            with contextlib.suppress(discord.HTTPException, discord.NotFound):
                await send_msg(ctx, embed=embed)

        if guild.voice_client:
            with contextlib.suppress(discord.HTTPException):
                await guild.voice_client.disconnect(force=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Voice(bot))
