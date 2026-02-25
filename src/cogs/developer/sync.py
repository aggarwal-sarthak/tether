from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class Sync(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="sync",
        description="Sync application commands",
        ignore_extra=False,
    )
    @require_permissions()
    async def sync(
        self,
        ctx: commands.Context,
        scope: str | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.author.id not in OWNER_IDS:
            return

        if scope == "guild":
            if ctx.guild is None:
                embed = request_embed(
                    ctx=ctx,
                    title="Sync Failed",
                    description="This command can only be used in a guild.",
                )
                await send_msg(ctx, embed=embed)
                return

            self.bot.tree.copy_global_to(guild=ctx.guild)
            synced = await self.bot.tree.sync(guild=ctx.guild)

            embed = request_embed(
                ctx=ctx,
                title="Guild Sync Complete",
                description=f"Synced `{len(synced)}` commands to this guild.",
            )
            await send_msg(ctx, embed=embed)
            return

        synced = await self.bot.tree.sync()

        embed = request_embed(
            ctx=ctx,
            title="Global Sync Complete",
            description=f"Globally synced `{len(synced)}` commands.",
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Sync(bot))
