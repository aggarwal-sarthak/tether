from __future__ import annotations

from typing import Final

from discord.ext import commands
from google import genai
from google.genai.errors import ClientError

from src.config.env import GEMINI_API_KEY
from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.checks.vote import require_vote
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

MAX_MESSAGES: Final[int] = 100


class Summarize(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    @commands.hybrid_command(
        name="summarize",
        description="Summarize the last N messages in the channel",
        ignore_extra=False,
    )
    @require_permissions(author=["read_message_history"], bot=["read_message_history"])
    @require_vote()
    @hybrid_cooldown(1, 60)
    async def summarize(
        self,
        ctx: commands.Context,
        count: int,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        if count <= 0 or count > MAX_MESSAGES:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Message Count",
                description=f"{MESSAGE_EMOJIS.failed} Message count must be between 1 and {MAX_MESSAGES}.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        lines: list[str] = []

        async for message in ctx.channel.history(limit=count):
            if message.author.bot or not message.content:
                continue
            lines.append(f"{message.author.display_name}: {message.content}")

        if not lines:
            embed = request_embed(
                ctx=ctx,
                title="Nothing to Summarize",
                description=f"{MESSAGE_EMOJIS.failed} No valid messages found in that range.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        lines.reverse()

        prompt = (
            "Summarize the following Discord conversation concisely. Focus on key points and decisions.\n\n"
            + "\n".join(lines)
        )

        try:
            response = await self.client.aio.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
            )
        except ClientError:
            embed = request_embed(
                ctx=ctx,
                title="Summarization Failed",
                description=f"{MESSAGE_EMOJIS.failed} Summarization request failed. Please try again later.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        summary = response.text

        if not summary:
            embed = request_embed(
                ctx=ctx,
                title="Summarization Failed",
                description=f"{MESSAGE_EMOJIS.failed} The summarization service returned an empty response.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} Channel Summary",
            description=summary[:4096],
        )

        embed.add_field(
            name="Messages Analyzed",
            value=str(len(lines)),
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Summarize(bot))
