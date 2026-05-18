import time

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg


class Ping(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="ping",
        aliases=["latency", "lat"],
        description="Show bot latency",
        ignore_extra=False,
    )
    @require_permissions(guild_only=False)
    @hybrid_cooldown(1, 5)
    async def ping(
        self,
        ctx: commands.Context,
    ) -> None:
        await defer_interaction(ctx)
        start = time.perf_counter()

        message = await send_msg(
            ctx,
            content="Measuring latency...",
            ephemeral=ctx.interaction is not None,
        )

        if ctx.interaction:
            message = await ctx.interaction.original_response()

        api_latency_ms = (time.perf_counter() - start) * 1000
        ws_latency_ms = self.bot.latency * 1000

        embed = request_embed(
            ctx=ctx,
            title="Ping",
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

        await message.edit(
            content=None,
            embed=embed,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Ping(bot))
