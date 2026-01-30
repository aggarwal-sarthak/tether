import time

from discord import Embed
from discord.ext import commands

from src.constants.colors import EMBED_COLOR


class Ping(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _respond(
        self,
        ctx: commands.Context,
        *,
        content: str | None = None,
        embed: Embed | None = None,
        ephemeral: bool = False,
    ):
        if ctx.interaction:
            await ctx.interaction.response.send_message(
                content=content,
                embed=embed,
                ephemeral=ephemeral,
            )
            return await ctx.interaction.original_response()

        return await ctx.send(
            content=content,
            embed=embed,
        )

    @commands.hybrid_command(
        name="ping",
        aliases=["latency", "lat"],
        description="Show bot latency",
    )
    @commands.cooldown(
        rate=1,
        per=5,
        type=commands.BucketType.user,
    )
    @commands.bot_has_permissions(send_messages=True)
    @commands.has_permissions(send_messages=True)
    async def ping(
        self,
        ctx: commands.Context,
    ) -> None:
        start = time.perf_counter()

        message = await self._respond(
            ctx,
            content="Measuring latency...",
            ephemeral=True if ctx.interaction else False,
        )

        api_latency_ms = (time.perf_counter() - start) * 1000
        ws_latency_ms = self.bot.latency * 1000

        embed = Embed(
            title="Pong",
            color=EMBED_COLOR,
        )
        embed.add_field(
            name="API Latency",
            value=f"`{api_latency_ms:.2f} ms`",
            inline=True,
        )
        embed.add_field(
            name="WebSocket Latency",
            value=f"`{ws_latency_ms:.2f} ms`",
            inline=True,
        )

        if ctx.interaction:
            await ctx.interaction.edit_original_response(
                content=None,
                embed=embed,
            )
        else:
            await message.edit(
                content=None,
                embed=embed,
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Ping(bot))
