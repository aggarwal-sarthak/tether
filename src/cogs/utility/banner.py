import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg
from src.core.views.banner import BannerView


class Banner(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="banner",
        aliases=["bn", "profilebanner"],
        description="Show a user's profile banner",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def banner(
        self,
        ctx: commands.Context,
        user: discord.User | discord.Member | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        target = user or ctx.author

        member = target if isinstance(target, discord.Member) else None

        if isinstance(target, discord.User):
            user_obj = target
        else:
            user_obj = await self.bot.fetch_user(target.id)

        banner_asset: discord.Asset | None = None

        if member and member.banner:
            banner_asset = member.banner
        elif user_obj.banner:
            banner_asset = user_obj.banner

        if banner_asset is None:
            await send_msg(
                ctx,
                content="This user does not have a global or server banner.",
                ephemeral=True,
            )
            return

        embed = request_embed(
            ctx=ctx,
            title=f"{user_obj}'s Banner",
        )
        embed.set_image(
            url=banner_asset.replace(size=1024).url,
        )

        view = BannerView(
            user=user_obj,
            member=member,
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
    await bot.add_cog(Banner(bot))
