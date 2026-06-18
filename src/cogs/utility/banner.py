import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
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
        await defer_interaction(ctx)

        target = user or ctx.author

        try:
            user_obj: discord.User | None = await self.bot.fetch_user(target.id)
        except (discord.NotFound, discord.HTTPException):
            user_obj = None

        if user_obj is None:
            embed = request_embed(ctx=ctx, title="User Not Found", description=f"{MESSAGE_EMOJIS.failed} Could not resolve that user.")
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        member: discord.Member | None = None
        if ctx.guild:
            try:
                member = await ctx.guild.fetch_member(target.id)
            except (discord.NotFound, discord.HTTPException):
                member = target if isinstance(target, discord.Member) else None

        server_banner: discord.Asset | None = None
        if ctx.guild:
            try:
                raw = await self.bot.http.request(
                    discord.http.Route("GET", f"/guilds/{ctx.guild.id}/members/{target.id}"),
                )
                banner_hash = raw.get("banner")
                if banner_hash:
                    fmt = "gif" if banner_hash.startswith("a_") else "png"
                    server_banner = discord.Asset(
                        self.bot._connection,
                        url=f"https://cdn.discordapp.com/guilds/{ctx.guild.id}/users/{target.id}/banners/{banner_hash}.{fmt}",
                        key=banner_hash,
                    )
            except (discord.HTTPException, discord.Forbidden):
                pass

        if user_obj.banner is None and server_banner is None:
            embed = request_embed(ctx=ctx, title="No Banner", description=f"{MESSAGE_EMOJIS.failed} This user does not have a banner set.")
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        banner_asset = server_banner or user_obj.banner
        embed = request_embed(
            ctx=ctx,
            title=f"{user_obj}'s Banner",
        )
        embed.set_image(
            url=banner_asset.replace(size=1024).url if banner_asset else "",
        )

        view = BannerView(
            user=user_obj,
            member=member,
            server_banner=server_banner,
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
