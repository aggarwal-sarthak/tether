from discord import Embed
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.constants.colors import EMBED_COLOR


class Sync(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="sync")
    async def sync(
        self,
        ctx: commands.Context,
        scope: str | None = None,
    ) -> None:
        if ctx.author.id not in OWNER_IDS:
            return

        if scope == "guild":
            if ctx.guild is None:
                embed = Embed(
                    title="Sync Failed",
                    description="This command can only be used in a guild.",
                    color=EMBED_COLOR,
                )
                await ctx.send(embed=embed)
                return

            self.bot.tree.copy_global_to(guild=ctx.guild)
            synced = await self.bot.tree.sync(guild=ctx.guild)

            embed = Embed(
                title="Guild Sync Complete",
                description=f"Synced `{len(synced)}` commands to this guild.",
                color=EMBED_COLOR,
            )
            embed.set_footer(text=f"Guild ID: {ctx.guild.id}")
            await ctx.send(embed=embed)
            return

        synced = await self.bot.tree.sync()

        embed = Embed(
            title="Global Sync Complete",
            description=f"Globally synced `{len(synced)}` commands.",
            color=EMBED_COLOR,
        )
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Sync(bot))
