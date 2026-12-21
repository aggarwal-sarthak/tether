from __future__ import annotations

from typing import Literal

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import default_region
from src.core.utils.send import defer_interaction, send_msg


class VVersion(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vversion",
        description="Show the current Valorant game version for a region",
        aliases=["vpatch", "vbuild"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vversion(self, ctx: commands.Context, region: Literal["na", "eu", "ap", "kr", "br", "latam"] | None = None) -> None:
        await defer_interaction(ctx)
        region = await default_region(self.bot, ctx.author.id, region)

        result = await self.bot.henrik.get_version(region)
        data = (result or {}).get("data")
        if not data:
            embed = request_embed(ctx=ctx, title="Version Unavailable", description="Failed to fetch the game version.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        embed = request_embed(ctx=ctx, title=f"Game Version . {region.upper()}")
        embed.add_field(name="Version", value=f"`{data.get('version_for_api', 'N/A')}`", inline=False)
        embed.add_field(name="Branch", value=f"`{data.get('branch', 'N/A')}`", inline=True)
        embed.add_field(name="Build", value=f"`{data.get('build_ver', 'N/A')}`", inline=True)
        embed.add_field(name="Build Date", value=f"`{data.get('build_date', 'N/A')}`", inline=True)
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VVersion(bot))
