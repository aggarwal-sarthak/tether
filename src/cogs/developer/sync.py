from discord.ext import commands

from src.config.env import OWNER_IDS


class Sync(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="sync")
    async def sync(self, ctx: commands.Context, scope: str | None = None) -> None:
        if ctx.author.id not in OWNER_IDS:
            return

        if scope == "guild":
            if ctx.guild is None:
                await ctx.send("[ERROR]: Guild only command.")
                return

            guild = ctx.guild
            self.bot.tree.copy_global_to(guild=guild)
            synced = await self.bot.tree.sync(guild=guild)

            await ctx.send(f"[SUCCESS]: Synced `{len(synced)}` commands.")
            return

        synced = await self.bot.tree.sync()
        await ctx.send(f"[SUCCESS]: Globally synced `{len(synced)}` commands.")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Sync(bot))
