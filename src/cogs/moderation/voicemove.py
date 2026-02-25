from __future__ import annotations

import asyncio
from typing import Iterable

import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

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
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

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
            await send_msg(
                ctx,
                content="You must be connected to a voice channel.",
                ephemeral=ctx.interaction is not None,
            )
            return

        target_channel = ctx.author.voice.channel

        moved = 0

        for member in members:
            if member.bot:
                continue
            try:
                await member.move_to(target_channel)
                moved += 1
            except (discord.Forbidden, discord.HTTPException):
                continue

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
            await send_msg(
                ctx,
                content="Voice move is already active in this server.",
                ephemeral=ctx.interaction is not None,
            )
            return

        if ctx.author.voice is None or ctx.author.voice.channel is None:
            await send_msg(
                ctx,
                content="You must be connected to a voice channel.",
                ephemeral=ctx.interaction is not None,
            )
            return

        self._ctx[guild_id] = ctx

        if ctx.guild.voice_client:
            await ctx.guild.voice_client.disconnect(force=True)

        channel = ctx.author.voice.channel
        await channel.connect()

        bot_member = ctx.guild.me
        if bot_member:
            await bot_member.edit(mute=True, deafen=True)

        self._previous_channel[guild_id] = channel.id
        self._timeouts[guild_id] = asyncio.create_task(
            self._failsafe_timeout(guild_id),
        )

        await send_msg(
            ctx,
            content=("I have joined your voice channel.\nMove me to another voice channel to mass-move members."),
            ephemeral=ctx.interaction is not None,
        )

    async def _failsafe_timeout(self, guild_id: int) -> None:
        await asyncio.sleep(FAILSAFE_TIMEOUT)

        if guild_id not in self._previous_channel:
            return

        guild = self.bot.get_guild(guild_id)
        if guild and guild.voice_client:
            await guild.voice_client.disconnect(force=True)

        self._previous_channel.pop(guild_id, None)
        self._ctx.pop(guild_id, None)
        self._timeouts.pop(guild_id, None)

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
            self._previous_channel.pop(guild_id, None)
            timeout_task = self._timeouts.pop(guild_id, None)
            if timeout_task:
                timeout_task.cancel()
            self._ctx.pop(guild_id, None)
            return

        if before.channel.id == after.channel.id:
            return

        source = before.channel
        target = after.channel

        self._previous_channel.pop(guild_id, None)

        timeout_task = self._timeouts.pop(guild_id, None)
        if timeout_task:
            timeout_task.cancel()

        moved = 0

        for user in source.members:
            if user.bot:
                continue
            try:
                await user.move_to(target)
                moved += 1
            except (discord.Forbidden, discord.HTTPException):
                continue

        ctx = self._ctx.pop(guild_id, None)

        if ctx:
            embed = request_embed(
                ctx=ctx,
                title="Voice Channel Mass Move",
            )
            embed.add_field(name="From", value=source.mention, inline=True)
            embed.add_field(name="To", value=target.mention, inline=True)
            embed.add_field(name="Members Moved", value=str(moved), inline=False)

            await send_msg(ctx, embed=embed)

        if guild.voice_client:
            await guild.voice_client.disconnect(force=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VoiceMove(bot))
