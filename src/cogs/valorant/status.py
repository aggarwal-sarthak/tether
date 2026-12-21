from __future__ import annotations

from typing import Literal

from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import default_region
from src.core.utils.send import defer_interaction, send_msg


_MAX_ISSUES = 10
_UPDATE_LENGTH = 300


def _english(contents: list[dict]) -> str | None:
    return next((c["content"] for c in contents if c.get("locale") == "en_US"), contents[0]["content"] if contents else None)


def _issue_title(issue: dict) -> str:
    return _english(issue.get("titles") or []) or "Untitled"


def _latest_update(issue: dict) -> str:
    updates = [u for u in issue.get("updates") or [] if u.get("publish", True)]
    latest = max(updates, key=lambda u: u.get("created_at") or "", default=None)
    text = _english((latest or {}).get("translations") or []) or "No details yet."
    if len(text) > _UPDATE_LENGTH:
        text = text[: _UPDATE_LENGTH - 1] + "…"
    return f"{text}\nSeverity: `{issue.get('incident_severity') or 'info'}`"


class VStatus(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="vstatus",
        description="Show Valorant server maintenances and incidents for a region",
        aliases=["vservers"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vstatus(self, ctx: commands.Context, region: Literal["na", "eu", "ap", "kr", "br", "latam"] | None = None) -> None:
        await defer_interaction(ctx)
        region = await default_region(self.bot, ctx.author.id, region)

        result = await self.bot.henrik.get_status(region)
        data = (result or {}).get("data")
        if data is None:
            embed = request_embed(ctx=ctx, title="Status Unavailable", description="Failed to fetch server status.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        issues = [("🛠️", i) for i in data.get("maintenances") or []] + [("⚠️", i) for i in data.get("incidents") or []]
        link = f"[Riot status page](https://status.riotgames.com/valorant?region={region}&locale=en_US)"
        embed = request_embed(
            ctx=ctx,
            title=f"Server Status . {region.upper()}",
            description=f"All systems operational.\n{link}" if not issues else link,
        )
        for icon, issue in issues[:_MAX_ISSUES]:
            embed.add_field(name=f"{icon} {_issue_title(issue)}"[:256], value=_latest_update(issue), inline=False)

        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VStatus(bot))
