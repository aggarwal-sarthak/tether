from __future__ import annotations

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg


async def _clone_channel(
    channel: discord.abc.GuildChannel,
    reason: str,
) -> discord.abc.GuildChannel:
    overwrites = channel.overwrites
    category = channel.category

    if isinstance(channel, discord.TextChannel):
        return await channel.guild.create_text_channel(
            name=channel.name,
            topic=channel.topic,
            slowmode_delay=channel.slowmode_delay,
            nsfw=channel.is_nsfw(),
            overwrites=overwrites,
            category=category,
            position=channel.position + 1,
            reason=reason,
        )

    if isinstance(channel, discord.VoiceChannel):
        return await channel.guild.create_voice_channel(
            name=channel.name,
            bitrate=channel.bitrate,
            user_limit=channel.user_limit,
            overwrites=overwrites,
            category=category,
            position=channel.position + 1,
            reason=reason,
        )

    if isinstance(channel, discord.StageChannel):
        return await channel.guild.create_stage_channel(
            name=channel.name,
            topic=getattr(channel, "topic", None),
            overwrites=overwrites,
            category=category,
            position=channel.position + 1,
            reason=reason,
        )

    if isinstance(channel, discord.ForumChannel):
        return await channel.guild.create_forum(
            name=channel.name,
            topic=channel.topic,
            slowmode_delay=channel.slowmode_delay,
            nsfw=channel.is_nsfw(),
            overwrites=overwrites,
            category=category,
            position=channel.position + 1,
            reason=reason,
        )

    return await channel.clone(reason=reason)


class Duplicate(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="duplicate",
        description="Clone a channel with the same settings into the same category",
        aliases=["clonechannel", "channelclone", "dupechannel"],
        ignore_extra=False,
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(1, 60)
    async def duplicate(
        self,
        ctx: commands.Context,
        channel: discord.abc.GuildChannel | None = None,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        target = channel or ctx.channel

        if not isinstance(target, discord.abc.GuildChannel):
            embed = request_embed(ctx=ctx, title="Invalid Channel", description=f"{MESSAGE_EMOJIS.failed} Cannot duplicate this channel type.")
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        reason = f"Channel duplicated by {ctx.author} ({ctx.author.id})"

        try:
            new_channel = await _clone_channel(target, reason)
            await new_channel.edit(position=target.position + 1, reason=reason)
        except discord.Forbidden:
            embed = request_embed(
                ctx=ctx, title="Missing Permissions", description=f"{MESSAGE_EMOJIS.failed} Bot lacks permission to create channels in this category."
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return
        except discord.HTTPException as exc:
            embed = request_embed(ctx=ctx, title="Failed", description=f"{MESSAGE_EMOJIS.failed} `{exc}`")
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} Channel Duplicated",
        )
        embed.add_field(name="Original", value=target.mention, inline=True)
        embed.add_field(name="Clone", value=new_channel.mention, inline=True)
        embed.add_field(name="Category", value=target.category.name if target.category else "None", inline=True)

        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Duplicate(bot))
