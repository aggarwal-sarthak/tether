from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import Iterable

log = logging.getLogger(__name__)

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

FAILSAFE_TIMEOUT = 60


class VoiceMove(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._previous_channel: dict[int, int] = {}
        self._ctx: dict[int, commands.Context] = {}
        self._timeouts: dict[int, asyncio.Task] = {}

    @commands.hybrid_command(
        name="voicemove",
        aliases=["vmove", "vdrag", "vm"],
        description="Move members by dragging the bot or directly mention members",
        ignore_extra=False,
    )
    @require_permissions(
        author=["move_members"],
        bot=["connect", "move_members", "mute_members", "deafen_members"],
    )
    @hybrid_cooldown(1, 30)
    async def voicemove(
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
            embed = request_embed(ctx=ctx, title="Not in Voice", description=f"{MESSAGE_EMOJIS.failed} You must be connected to a voice channel.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        target_channel = ctx.author.voice.channel

        results = await asyncio.gather(
            *(member.move_to(target_channel) for member in members if not member.bot),
            return_exceptions=True,
        )
        moved = sum(1 for r in results if r is None)

        embed = request_embed(
            ctx=ctx,
            title="Voice Move Executed",
        )
        embed.add_field(
            name="Target Channel",
            value=target_channel.mention,
            inline=False,
        )
        embed.add_field(
            name="Members Moved",
            value=str(moved),
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )

    async def _drag_mode(self, ctx: commands.Context) -> None:
        guild_id = ctx.guild.id

        if guild_id in self._previous_channel:
            embed = request_embed(ctx=ctx, title="Already Active", description=f"{MESSAGE_EMOJIS.warning} Voice move is already active in this server.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        if ctx.author.voice is None or ctx.author.voice.channel is None:
            embed = request_embed(ctx=ctx, title="Not in Voice", description=f"{MESSAGE_EMOJIS.failed} You must be connected to a voice channel.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        if ctx.guild.voice_client:
            await ctx.guild.voice_client.disconnect(force=True)

        channel = ctx.author.voice.channel
        try:
            await channel.connect()
        except (discord.ClientException, asyncio.TimeoutError):
            embed = request_embed(ctx=ctx, title="Connection Failed", description=f"{MESSAGE_EMOJIS.failed} Failed to join the voice channel.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return
        except Exception as exc:
            log.exception("Unexpected error joining voice channel: %s", exc)
            embed = request_embed(ctx=ctx, title="Unexpected Error", description=f"{MESSAGE_EMOJIS.failed} An error occurred while joining the voice channel.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        bot_member = ctx.guild.me
        if bot_member:
            try:
                await bot_member.edit(mute=True, deafen=True)
            except (discord.Forbidden, discord.HTTPException):
                pass

        self._ctx[guild_id] = ctx
        self._previous_channel[guild_id] = channel.id
        self._timeouts[guild_id] = asyncio.create_task(
            self._failsafe_timeout(guild_id),
        )

        embed = request_embed(
            ctx=ctx,
            title="Voice Move Active",
            description=f"{MESSAGE_EMOJIS.success} I have joined your voice channel. Move me to another channel to mass-move all members.",
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    def _cleanup_guild(self, guild_id: int) -> commands.Context | None:
        self._previous_channel.pop(guild_id, None)
        timeout_task = self._timeouts.pop(guild_id, None)
        if timeout_task:
            timeout_task.cancel()
        return self._ctx.pop(guild_id, None)

    async def _failsafe_timeout(self, guild_id: int) -> None:
        await asyncio.sleep(FAILSAFE_TIMEOUT)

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
            embed = request_embed(
                ctx=ctx,
                title="Voice Channel Mass Move",
            )
            embed.add_field(name="From", value=source.mention, inline=True)
            embed.add_field(name="To", value=target.mention, inline=True)
            embed.add_field(name="Members Moved", value=str(moved), inline=False)

            with contextlib.suppress(discord.HTTPException, discord.NotFound):
                await send_msg(ctx, embed=embed)

        if guild.voice_client:
            with contextlib.suppress(discord.HTTPException):
                await guild.voice_client.disconnect(force=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VoiceMove(bot))
