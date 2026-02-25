from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.hierarchy import require_hierarchy
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Kick(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="kick",
        description="Kick a member from the server",
        ignore_extra=False,
    )
    @require_permissions(author=["kick_members"], bot=["kick_members"])
    @hybrid_cooldown(1, 10)
    @require_hierarchy("member")
    async def kick(
        self,
        ctx: commands.Context,
        member: commands.MemberConverter,
        *,
        reason: str | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        await member.kick(reason=reason)

        embed = request_embed(
            ctx=ctx,
            title="Member Kicked",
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
    await bot.add_cog(Kick(bot))
