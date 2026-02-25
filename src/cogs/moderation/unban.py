from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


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
        user: commands.UserConverter,
        *,
        reason: str | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        try:
            await ctx.guild.unban(user, reason=reason)
        except Exception:
            await send_msg(
                ctx,
                content="This user is not banned.",
                ephemeral=ctx.interaction is not None,
            )
            return

        embed = request_embed(
            ctx=ctx,
            title="Member Unbanned",
        )
        embed.add_field(
            name="User",
            value=f"{user} (`{user.id}`)",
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
    await bot.add_cog(Unban(bot))
