from __future__ import annotations

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


async def check_hierarchy(ctx: commands.Context, target: discord.Member) -> bool:
    """Check role hierarchy after converters have run. Returns False and sends error if blocked."""
    guild = ctx.guild
    if guild is None:
        return False

    if target.id == guild.owner_id:
        embed = request_embed(ctx=ctx, title="Cannot Act", description=f"{MESSAGE_EMOJIS.failed} You cannot act on the server owner.")
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
        return False

    if target.id == ctx.author.id:
        embed = request_embed(ctx=ctx, title="Cannot Act", description=f"{MESSAGE_EMOJIS.failed} You cannot target yourself.")
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
        return False

    author = ctx.author if isinstance(ctx.author, discord.Member) else None
    if author and target.top_role >= author.top_role:
        embed = request_embed(ctx=ctx, title="Cannot Act", description=f"{MESSAGE_EMOJIS.failed} Target has equal or higher role than you.")
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
        return False

    if target.top_role >= guild.me.top_role:
        embed = request_embed(ctx=ctx, title="Cannot Act", description=f"{MESSAGE_EMOJIS.failed} Target has equal or higher role than me.")
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
        return False

    return True


async def send_moderation_embed(
    ctx: commands.Context,
    *,
    title: str,
    user: discord.Member | discord.User,
    reason: str | None,
) -> None:
    embed = request_embed(ctx=ctx, title=title)
    embed.add_field(name="User", value=f"{user} (`{user.id}`)", inline=False)
    embed.add_field(name="Moderator", value=f"{ctx.author} (`{ctx.author.id}`)", inline=False)
    embed.add_field(name="Reason", value=reason or "No reason provided.", inline=False)
    await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    if ctx.guild:
        ctx.bot.dispatch(
            "tether_moderation",
            guild=ctx.guild,
            action=title,
            moderator=ctx.author,
            target=user,
            reason=reason,
        )


async def apply_channel_permission(
    ctx: commands.Context,
    channels: list[discord.TextChannel],
    *,
    title: str,
    success_label: str,
    permission: str,
    value: bool | None,
) -> None:
    if ctx.guild is None:
        return

    if not hasattr(discord.PermissionOverwrite(), permission):
        raise ValueError(f"Invalid permission name: {permission!r}")

    everyone = ctx.guild.default_role
    success: list[str] = []
    failed: list[str] = []

    for channel in channels:
        try:
            overwrite = channel.overwrites_for(everyone)
            setattr(overwrite, permission, value)
            await channel.set_permissions(everyone, overwrite=overwrite)
            success.append(channel.mention)
        except (discord.Forbidden, discord.HTTPException):
            failed.append(channel.mention)

    embed = request_embed(ctx=ctx, title=title)
    if success:
        v = ", ".join(success)
        embed.add_field(name=success_label, value=v[:1021] + "..." if len(v) > 1024 else v, inline=False)
    if failed:
        v = ", ".join(failed)
        embed.add_field(name="Failed", value=v[:1021] + "..." if len(v) > 1024 else v, inline=False)

    await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def voice_deafen_action(
    ctx: commands.Context,
    members: list[discord.Member],
    deafen: bool,
    reason: str | None,
) -> None:
    action_label = "Deafened" if deafen else "Undeafened"
    title = f"Member(s) Voice {action_label}"
    error_msg = f"Please provide at least one member to voice {'deafen' if deafen else 'undeafen'}."

    if not members:
        embed = request_embed(ctx=ctx, title="No Members Provided", description=f"{MESSAGE_EMOJIS.failed} {error_msg}")
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
        return

    actioned: list[str] = []
    skipped_voice: list[str] = []
    skipped_perm: list[str] = []

    for member in members:
        if member.voice is None:
            skipped_voice.append(f"{member} (`{member.id}`)")
            continue
        try:
            await member.edit(deafen=deafen, reason=reason)
            actioned.append(f"{member} (`{member.id}`)")
        except (discord.Forbidden, discord.HTTPException):
            skipped_perm.append(f"{member} (`{member.id}`)")

    embed = request_embed(ctx=ctx, title=title)
    embed.add_field(name="Moderator", value=f"{ctx.author} (`{ctx.author.id}`)", inline=False)
    embed.add_field(name="Reason", value=reason or "No reason provided.", inline=False)
    if actioned:
        v = "\n".join(actioned)
        embed.add_field(name=f"{action_label} ({len(actioned)})", value=v[:1021] + "..." if len(v) > 1024 else v, inline=False)
    if skipped_voice:
        v = "\n".join(skipped_voice)
        embed.add_field(name=f"Skipped: Not in Voice ({len(skipped_voice)})", value=v[:1021] + "..." if len(v) > 1024 else v, inline=False)
    if skipped_perm:
        v = "\n".join(skipped_perm)
        embed.add_field(name=f"Skipped: No Permission ({len(skipped_perm)})", value=v[:1021] + "..." if len(v) > 1024 else v, inline=False)

    await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def voice_mute_action(
    ctx: commands.Context,
    members: list[discord.Member],
    mute: bool,
    reason: str | None,
) -> None:
    action_label = "Muted" if mute else "Unmuted"
    title = f"Member(s) Voice {action_label}"
    error_msg = f"Please provide at least one member to voice {'mute' if mute else 'unmute'}."

    if not members:
        embed = request_embed(ctx=ctx, title="No Members Provided", description=f"{MESSAGE_EMOJIS.failed} {error_msg}")
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
        return

    actioned: list[str] = []
    skipped_voice: list[str] = []
    skipped_perm: list[str] = []

    for member in members:
        if member.voice is None:
            skipped_voice.append(f"{member} (`{member.id}`)")
            continue
        try:
            await member.edit(mute=mute, reason=reason)
            actioned.append(f"{member} (`{member.id}`)")
        except (discord.Forbidden, discord.HTTPException):
            skipped_perm.append(f"{member} (`{member.id}`)")

    embed = request_embed(ctx=ctx, title=title)
    embed.add_field(name="Moderator", value=f"{ctx.author} (`{ctx.author.id}`)", inline=False)
    embed.add_field(name="Reason", value=reason or "No reason provided.", inline=False)
    if actioned:
        v = "\n".join(actioned)
        embed.add_field(name=f"{action_label} ({len(actioned)})", value=v[:1021] + "..." if len(v) > 1024 else v, inline=False)
    if skipped_voice:
        v = "\n".join(skipped_voice)
        embed.add_field(name=f"Skipped: Not in Voice ({len(skipped_voice)})", value=v[:1021] + "..." if len(v) > 1024 else v, inline=False)
    if skipped_perm:
        v = "\n".join(skipped_perm)
        embed.add_field(name=f"Skipped: No Permission ({len(skipped_perm)})", value=v[:1021] + "..." if len(v) > 1024 else v, inline=False)

    await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)