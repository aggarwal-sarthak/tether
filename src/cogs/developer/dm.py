import discord
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class DirectMessage(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="dm",
        description="Send a direct message to a user by ID",
        ignore_extra=False,
    )
    @require_permissions()
    async def dm(
        self,
        ctx: commands.Context,
        user_id: int,
        *,
        text: str,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.author.id not in OWNER_IDS:
            return

        try:
            user = await self.bot.fetch_user(user_id)
        except discord.NotFound:
            embed = request_embed(
                ctx=ctx,
                title="DM Failed",
                description="User not found",
            )
            await send_msg(ctx, embed=embed)
            return

        chunks = [text[i : i + 2000] for i in range(0, len(text), 2000)]

        try:
            for chunk in chunks:
                await user.send(chunk)
        except discord.Forbidden:
            embed = request_embed(
                ctx=ctx,
                title="DM Failed",
                description="Cannot send DM to this user",
            )
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(
            ctx=ctx,
            title="DM Sent",
            description=f"Message sent to `{user}` (`{user.id}`)",
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DirectMessage(bot))
