import re

import aiohttp
import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.pagination import SimplePagination

_URBAN_API = "https://api.urbandictionary.com/v0/define"
_BRACKET_RE = re.compile(r"\[(.+?)\]")


def _clean(text: str) -> str:
    return _BRACKET_RE.sub(r"\1", text)


class Urban(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="urban",
        description="Look up a term on Urban Dictionary",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def urban(
        self,
        ctx: commands.Context,
        *,
        term: str,
    ) -> None:
        await defer_interaction(ctx)

        async with aiohttp.ClientSession() as session:
            async with session.get(_URBAN_API, params={"term": term}) as resp:
                if resp.status != 200:
                    embed = request_embed(ctx=ctx, title="Lookup Failed", description=f"{MESSAGE_EMOJIS.failed} Could not reach Urban Dictionary. Try again later.")
                    await send_msg(ctx, embed=embed, ephemeral=True)
                    return

                data = await resp.json()

        results = data.get("list", [])
        if not results:
            embed = request_embed(ctx=ctx, title="No Results", description=f"{MESSAGE_EMOJIS.failed} No Urban Dictionary results found for **{term}**.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        pages: list[discord.Embed] = []

        for entry in results[:5]:
            definition = _clean(entry["definition"])

            embed = request_embed(
                ctx=ctx,
                title=entry["word"],
                description=(f"{definition}"),
            )
            pages.append(embed)

        if len(pages) == 1:
            await send_msg(ctx, embed=pages[0])
            return

        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Urban(bot))
