import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg
from src.core.views.avatar import AvatarView


class Avatar(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="avatar",
        aliases=["av", "pfp", "icon"],
        description="Show a user's avatar",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def avatar(
        self,
        ctx: commands.Context,
        user: discord.User | discord.Member | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        target = user or ctx.author

        embed = request_embed(
            ctx=ctx,
            title=f"{target}'s Avatar",
        )
        embed.set_image(url=target.display_avatar.url)

        view = AvatarView(
            target=target,
            owner_id=ctx.author.id,
        )

        message = await send_msg(
            ctx,
            embed=embed,
            view=view,
            ephemeral=ctx.interaction is not None,
        )

        if ctx.interaction:
            view.message = await ctx.interaction.original_response()
        else:
            view.message = message


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Avatar(bot))
