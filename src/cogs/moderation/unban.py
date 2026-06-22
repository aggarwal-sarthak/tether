from __future__ import annotations

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.moderation import send_moderation_embed
from src.core.utils.send import defer_interaction, send_msg


class Unban(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="unban",
        description="Unban a user from the server",
        ignore_extra=False,
    )
    @require_permissions(author=["ban_members"], bot=["ban_members"])
    @hybrid_cooldown(1, 10)
    async def unban(
        self,
        ctx: commands.Context,
        user: discord.User,
        *,
        reason: str | None = None,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        audit_reason = f"Unbanned by {ctx.author} for {reason}" if reason else f"Unbanned by {ctx.author}"
        try:
            await ctx.guild.unban(user, reason=audit_reason)
        except discord.NotFound:
            embed = request_embed(ctx=ctx, title="Not Banned", description=f"{MESSAGE_EMOJIS.failed} {user} is not banned from this server.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return
        except discord.Forbidden:
            embed = request_embed(ctx=ctx, title="Missing Permissions", description=f"{MESSAGE_EMOJIS.failed} I do not have permission to unban members.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return
        except discord.HTTPException:
            embed = request_embed(ctx=ctx, title="Unban Failed", description=f"{MESSAGE_EMOJIS.failed} An error occurred while unbanning this user.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        await send_moderation_embed(ctx, title="Member Unbanned", user=user, reason=reason)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Unban(bot))