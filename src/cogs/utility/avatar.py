import discord
from discord.ext import commands

from src.constants.colors import EMBED_COLOR
from src.core.views.avatar import AvatarView


class Avatar(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="avatar",
        aliases=["av", "pfp", "icon"],
    )
    @commands.bot_has_permissions(embed_links=True)
    @commands.has_permissions(send_messages=True)
    @commands.cooldown(
        rate=1,
        per=5,
        type=commands.BucketType.user,
    )
    async def avatar(
        self,
        ctx: commands.Context,
        user: discord.User | discord.Member | None = None,
    ) -> None:
        target = user or ctx.author

        embed = discord.Embed(
            title=f"{target}'s Global Avatar",
            color=EMBED_COLOR,
        )
        embed.set_image(url=target.display_avatar.url)

        view = AvatarView(
            target=target,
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
            message = await ctx.reply(embed=embed, view=view)
            view.message = message


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Avatar(bot))
