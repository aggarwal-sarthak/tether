import discord
from discord.ext import commands

from src.constants.colors import EMBED_COLOR
from src.core.views.banner import BannerView


class Banner(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="banner",
        aliases=["bn", "profilebanner"],
        description="Show a user's profile banner",
    )
    @commands.cooldown(
        rate=1,
        per=10,
        type=commands.BucketType.user,
    )
    @commands.bot_has_permissions(embed_links=True)
    @commands.has_permissions(send_messages=True)
    async def banner(
        self,
        ctx: commands.Context,
        user: discord.User | discord.Member | None = None,
    ) -> None:
        target = user or ctx.author

        member = target if isinstance(target, discord.Member) else None
        user_obj = target if isinstance(target, discord.User) else await self.bot.fetch_user(target.id)

        if not user_obj.banner and not (member and member.banner):
            message = "This user does not have a global or server banner."

            if ctx.interaction:
                await ctx.interaction.response.send_message(
                    message,
                    ephemeral=True,
                )
            else:
                await ctx.send(message)

            return

        embed = discord.Embed(
            title=f"{user_obj} . Global Banner",
            color=EMBED_COLOR,
        )
        embed.set_image(
            url=user_obj.banner.replace(size=1024).url,
        )

        view = BannerView(
            user=user_obj,
            member=member,
            owner_id=ctx.author.id,
        )

        if ctx.interaction:
            await ctx.interaction.response.send_message(
                embed=embed,
                view=view,
                ephemeral=True,
            )
            view.message = await ctx.interaction.original_response()
        else:
            message = await ctx.send(
                embed=embed,
                view=view,
            )
            view.message = message


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Banner(bot))
