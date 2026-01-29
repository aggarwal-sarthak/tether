import time

from discord.ext import commands


class Ping(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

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

        if ctx.interaction:
            await ctx.interaction.response.send_message(
                "Pinging...",
                ephemeral=True,
            )
            message = await ctx.interaction.original_response()
        else:
            message = await ctx.send("Pinging...")

        api_latency_ms = (time.perf_counter() - start) * 1000
        ws_latency_ms = self.bot.latency * 1000

        content = f"API Latency: `{api_latency_ms:.2f} ms`\nWebSocket Latency: `{ws_latency_ms:.2f} ms`"

        if ctx.interaction:
            await ctx.interaction.edit_original_response(
                content=content,
            )
        else:
            await message.edit(
                content=content,
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Ping(bot))
