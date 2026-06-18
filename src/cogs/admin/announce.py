from __future__ import annotations

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.checks.vote import require_vote
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.announce import EmbedCreator


class Announce(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="announce",
        description="Create and send a customizable announcement embed",
        aliases=["embed", "ann"],
        ignore_extra=False,
    )
    @require_permissions(author=["manage_messages"])
    @require_vote()
    @hybrid_cooldown(1, 60)
    async def announce(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        view = EmbedCreator(author_id=ctx.author.id, ctx=ctx)
        await send_msg(ctx, embed=view.embed, view=view, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Announce(bot))
