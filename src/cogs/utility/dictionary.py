from __future__ import annotations

import aiohttp
import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.pagination import SimplePagination

_DICT_URL = "https://api.dictionaryapi.dev/api/v2/entries/en"


def _build_pages(ctx: commands.Context, word: str, entries: list[dict]) -> list[discord.Embed]:
    pages: list[discord.Embed] = []

    for entry in entries:
        phonetic = entry.get("phonetic", "")
        if not phonetic:
            for ph in entry.get("phonetics", []):
                if ph.get("text"):
                    phonetic = ph["text"]
                    break

        title = word.capitalize()
        if phonetic:
            title += f"  {phonetic}"

        for meaning in entry.get("meanings", []):
            pos = meaning.get("partOfSpeech", "")
            definitions = meaning.get("definitions", [])
            synonyms = meaning.get("synonyms", [])
            antonyms = meaning.get("antonyms", [])

            lines: list[str] = []
            for i, defn in enumerate(definitions[:4], 1):
                d = defn.get("definition", "")
                example = defn.get("example", "")
                lines.append(f"**{i}.** {d}")
                if example:
                    lines.append(f"> *{example}*")

            embed = request_embed(
                ctx=ctx,
                title=title,
                description=f"*{pos}*\n\n" + "\n".join(lines) if lines else f"*{pos}*",
            )

            if synonyms:
                embed.add_field(
                    name="Synonyms",
                    value=", ".join(f"`{s}`" for s in synonyms[:8]),
                    inline=False,
                )
            if antonyms:
                embed.add_field(
                    name="Antonyms",
                    value=", ".join(f"`{a}`" for a in antonyms[:8]),
                    inline=False,
                )

            pages.append(embed)

    return pages


class Dictionary(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="define",
        description="Look up a word in the dictionary",
        aliases=["dict", "definition", "meaning"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def define(self, ctx: commands.Context, *, word: str) -> None:
        await defer_interaction(ctx)

        word = word.strip().lower()

        async with aiohttp.ClientSession() as session:
            async with session.get(f"{_DICT_URL}/{word}") as resp:
                if resp.status == 404:
                    embed = request_embed(
                        ctx=ctx,
                        title="Word Not Found",
                        description=f"{MESSAGE_EMOJIS.failed} No definition found for `{word}`.",
                    )
                    await send_msg(ctx, embed=embed)
                    return

                if resp.status != 200:
                    embed = request_embed(
                        ctx=ctx,
                        title="Lookup Failed",
                        description=f"{MESSAGE_EMOJIS.failed} API returned HTTP `{resp.status}`.",
                    )
                    await send_msg(ctx, embed=embed)
                    return

                data = await resp.json()

        pages = _build_pages(ctx, word, data)

        if not pages:
            embed = request_embed(
                ctx=ctx,
                title="No Definitions",
                description=f"{MESSAGE_EMOJIS.failed} Found `{word}` but no definitions are available.",
            )
            await send_msg(ctx, embed=embed)
            return

        if len(pages) == 1:
            await send_msg(ctx, embed=pages[0])
            return

        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @define.error
    async def define_error(self, ctx: commands.Context, error: commands.CommandError) -> None:
        if isinstance(error, commands.MissingRequiredArgument):
            embed = request_embed(
                ctx=ctx,
                title="Usage",
                description=("`define <word>`\n\n**Examples:**\n`define serendipity`\n`define ephemeral`\n`define run`"),
            )
            await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Dictionary(bot))
