from __future__ import annotations

from pathlib import Path

from discord.ext import commands

from src.core.checks.owner import require_owner
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_COGS_ROOT = Path(__file__).parents[2] / "cogs"
_SRC_ROOT  = Path(__file__).parents[2]


def _module_from_path(path: Path) -> str:
    relative = path.relative_to(_SRC_ROOT)
    return "src." + ".".join(relative.with_suffix("").parts)


def _find_cog_module(name: str) -> str | None:
    name_lower = name.lower().replace("-", "_")
    for file in _COGS_ROOT.rglob("*.py"):
        if file.name.startswith("_"):
            continue
        if file.stem.lower() == name_lower:
            return _module_from_path(file)
    return None


class Reload(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="reload",
        description="Reload a cog by name, or all cogs",
        ignore_extra=False,
    )
    @require_owner()
    async def reload(self, ctx: commands.Context, cog: str | None = None) -> None:
        await defer_interaction(ctx)

        if cog is None or cog.lower() == "all":
            success, failed = [], []
            for ext in list(self.bot.extensions):
                try:
                    await self.bot.reload_extension(ext)
                    success.append(ext.split(".")[-1])
                except Exception as exc:
                    failed.append(f"`{ext.split('.')[-1]}`: {exc}")

            lines = [f"Reloaded `{len(success)}` cogs."]
            if failed:
                lines.append("\n**Failed:**\n" + "\n".join(failed))

            embed = request_embed(ctx=ctx, title="Reload All", description="\n".join(lines))
            await send_msg(ctx, embed=embed)
            return

        module = _find_cog_module(cog)

        if module is None:
            embed = request_embed(
                ctx=ctx,
                title="Cog Not Found",
                description=f"No cog file matching `{cog}` found.",
            )
            await send_msg(ctx, embed=embed)
            return

        try:
            if module in self.bot.extensions:
                await self.bot.reload_extension(module)
                action = "Reloaded"
            else:
                await self.bot.load_extension(module)
                action = "Loaded"
        except Exception as exc:
            embed = request_embed(
                ctx=ctx,
                title="Reload Failed",
                description=f"```\n{exc}\n```",
            )
            await send_msg(ctx, embed=embed)
            return

        embed = request_embed(
            ctx=ctx,
            title=f"{action} Cog",
            description=f"`{module}`",
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Reload(bot))
