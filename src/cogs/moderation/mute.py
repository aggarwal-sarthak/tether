from __future__ import annotations

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.muted import get_muted_config
from src.core.utils.moderation import check_hierarchy, send_moderation_embed
from src.core.utils.send import defer_interaction, send_msg


class Mute(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="mute",
        description="Mute a member using the configured muted role",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_roles"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def mute(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        if not await check_hierarchy(ctx, member):
            return

        cfg = await get_muted_config(self.bot, ctx.guild.id)
        role_id: int | None = cfg.get("role")

        if not role_id:
            embed = request_embed(
                ctx=ctx,
                title="No Muted Role Configured",
                description=(
                    f"{MESSAGE_EMOJIS.failed} No muted role has been set up for this server.\n\n"
                    "Run `setup mutedrole <role>` to configure one."
                ),
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        muted_role = ctx.guild.get_role(role_id)

        if muted_role is None:
            embed = request_embed(
                ctx=ctx,
                title="Muted Role Not Found",
                description=(
                    f"{MESSAGE_EMOJIS.failed} The configured muted role no longer exists.\n\n"
                    "Run `setup mutedrole <role>` to set a new one."
                ),
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        if muted_role in member.roles:
            embed = request_embed(
                ctx=ctx,
                title="Already Muted",
                description=f"{MESSAGE_EMOJIS.warning} {member.mention} is already muted.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        try:
            await member.add_roles(muted_role, reason=reason)
        except discord.Forbidden:
            embed = request_embed(
                ctx=ctx,
                title="Missing Permissions",
                description=f"{MESSAGE_EMOJIS.failed} I do not have permission to assign the muted role.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return
        except discord.HTTPException:
            embed = request_embed(
                ctx=ctx,
                title="Mute Failed",
                description=f"{MESSAGE_EMOJIS.failed} An error occurred while muting this member.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        await send_moderation_embed(ctx, title="Member Muted", user=member, reason=reason)

    @commands.hybrid_command(
        name="unmute",
        description="Remove the muted role from a member",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_roles"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def unmute(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        if not await check_hierarchy(ctx, member):
            return

        cfg = await get_muted_config(self.bot, ctx.guild.id)
        role_id: int | None = cfg.get("role")

        if not role_id:
            embed = request_embed(
                ctx=ctx,
                title="No Muted Role Configured",
                description=(
                    f"{MESSAGE_EMOJIS.failed} No muted role has been set up for this server.\n\n"
                    "Run `setup mutedrole <role>` to configure one."
                ),
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        muted_role = ctx.guild.get_role(role_id)

        if muted_role is None:
            embed = request_embed(
                ctx=ctx,
                title="Muted Role Not Found",
                description=(
                    f"{MESSAGE_EMOJIS.failed} The configured muted role no longer exists.\n\n"
                    "Run `setup mutedrole <role>` to set a new one."
                ),
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        if muted_role not in member.roles:
            embed = request_embed(
                ctx=ctx,
                title="Not Muted",
                description=f"{MESSAGE_EMOJIS.warning} {member.mention} does not have the muted role.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        try:
            await member.remove_roles(muted_role, reason=reason)
        except discord.Forbidden:
            embed = request_embed(
                ctx=ctx,
                title="Missing Permissions",
                description=f"{MESSAGE_EMOJIS.failed} I do not have permission to remove the muted role.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return
        except discord.HTTPException:
            embed = request_embed(
                ctx=ctx,
                title="Unmute Failed",
                description=f"{MESSAGE_EMOJIS.failed} An error occurred while unmuting this member.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        await send_moderation_embed(ctx, title="Member Unmuted", user=member, reason=reason)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Mute(bot))
