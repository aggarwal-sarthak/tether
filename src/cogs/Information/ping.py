import time

import discord
from discord import app_commands
from discord.ext import commands


class Ping(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="ping", aliases=["latency"], help="Show bot latency")
    async def ping(self, ctx: commands.Context) -> None:
        start = time.perf_counter()
        message = await ctx.send("Pinging...")
        api_latency_ms = (time.perf_counter() - start) * 1000
        ws_latency_ms = self.bot.latency * 1000

        await message.edit(content=(f"API Latency: `{api_latency_ms:.2f} ms`\nWebSocket Latency: `{ws_latency_ms:.2f} ms`"))

    @app_commands.command(name="ping", description="Show bot latency")
    async def ping_slash(self, interaction: discord.Interaction) -> None:
        start = time.perf_counter()
        await interaction.response.send_message("Pinging...", ephemeral=True)
        api_latency_ms = (time.perf_counter() - start) * 1000
        ws_latency_ms = self.bot.latency * 1000

        await interaction.edit_original_response(
            content=(f"API Latency: `{api_latency_ms:.2f} ms`\nWebSocket Latency: `{ws_latency_ms:.2f} ms`")
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Ping(bot))
