from discord.ext import commands

from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Ban(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="ban",
        description="Ban a member from the server",
    )
    @commands.cooldown(
        rate=1,
        per=5,
        type=commands.BucketType.user,
    )
    @commands.bot_has_permissions(ban_members=True, send_messages=True)
    @commands.has_permissions(ban_members=True, send_messages=True)
    async def ban(
        self,
        ctx: commands.Context,
        member: commands.MemberConverter,
        *,
        reason: str | None = None,
    ) -> None:
        if ctx.guild is None:
            return

        if member == ctx.author:
            await send_msg(
                ctx,
                content="You cannot ban yourself.",
                ephemeral=ctx.interaction is not None,
            )
            return

        if member == ctx.guild.owner:
            await send_msg(
                ctx,
                content="You cannot ban the server owner.",
                ephemeral=ctx.interaction is not None,
            )
            return

        if member.top_role >= ctx.author.top_role and ctx.author != ctx.guild.owner:
            await send_msg(
                ctx,
                content="You cannot ban a member with an equal or higher role.",
                ephemeral=ctx.interaction is not None,
            )
            return

        await member.ban(reason=reason)

        embed = request_embed(
            ctx=ctx,
            title="Member Banned",
        )
        embed.add_field(
            name="User",
            value=f"{member} (`{member.id}`)",
            inline=False,
        )
        embed.add_field(
            name="Moderator",
            value=f"{ctx.author} (`{ctx.author.id}`)",
            inline=False,
        )
        embed.add_field(
            name="Reason",
            value=reason or "No reason provided.",
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Ban(bot))
