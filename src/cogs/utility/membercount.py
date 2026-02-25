from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class MemberCount(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="membercount",
        aliases=["mc", "membercounts"],
        description="Show server member statistics",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def membercount(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        guild = ctx.guild

        total = guild.member_count
        bots = sum(1 for m in guild.members if m.bot)
        humans = total - bots

        embed = request_embed(
            ctx=ctx,
            title="Member Count",
            description=(f"Total . `{total}`\nHumans . `{humans}`\nBots . `{bots}`"),
        )

        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(MemberCount(bot))
