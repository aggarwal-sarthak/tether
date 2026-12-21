from __future__ import annotations

from typing import Literal

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import default_region
from src.core.utils.send import defer_interaction, send_msg


class VQueue(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vqueue",
        description="Show which Valorant queues are open in a region",
        aliases=["vqueues", "vmodes"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vqueue(self, ctx: commands.Context, region: Literal["na", "eu", "ap", "kr", "br", "latam"] | None = None) -> None:
        await defer_interaction(ctx)
        region = await default_region(self.bot, ctx.author.id, region)

        result = await self.bot.henrik.get_queue_status(region)
        queues = (result or {}).get("data") or []
        if not queues:
            embed = request_embed(ctx=ctx, title="Queue Status Unavailable", description="Failed to fetch queue status.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        lines = [
            f"{'🟢' if q.get('enabled') else '🔴'} **{q.get('mode', q.get('mode_id', '?'))}**"
            + (" · Ranked" if q.get("ranked") else "")
            + f" · {(q.get('party_size') or {}).get('max', '?')} max party"
            for q in sorted(queues, key=lambda q: not q.get("enabled"))
        ]
        embed = request_embed(ctx=ctx, title=f"Queue Status . {region.upper()}", description="\n".join(lines)[:4096])
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VQueue(bot))
