import io
import textwrap

import aiohttp
import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

CARD_WIDTH = 900
CARD_HEIGHT = 300
AVATAR_SIZE = 100
PADDING = 40
AVATAR_PADDING = 30
BG_COLOR = (30, 30, 30)
TEXT_COLOR = (255, 255, 255)
NAME_COLOR = (180, 180, 180)
QUOTE_MARK_COLOR = (100, 100, 100)
MAX_TEXT_WIDTH = CARD_WIDTH - AVATAR_SIZE - PADDING * 3 - AVATAR_PADDING


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""

    for word in words:
        test = f"{current} {word}".strip()
        bbox = font.getbbox(test)
        if bbox[2] - bbox[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def _circle_crop(img: Image.Image, size: int) -> Image.Image:
    img = img.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)
    result = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    result.paste(img, (0, 0), mask)
    return result


async def _fetch_avatar(url: str) -> Image.Image:
    async with aiohttp.ClientSession() as session, session.get(url) as resp:
        data = await resp.read()
    return Image.open(io.BytesIO(data)).convert("RGBA")


def _build_quote_image(
    avatar: Image.Image,
    username: str,
    text: str,
) -> discord.File:
    try:
        text_font = ImageFont.truetype("arial.ttf", 28)
        name_font = ImageFont.truetype("arial.ttf", 22)
        quote_font = ImageFont.truetype("arial.ttf", 80)
    except OSError:
        text_font = ImageFont.load_default()
        name_font = text_font
        quote_font = text_font

    lines = _wrap_text(text, text_font, MAX_TEXT_WIDTH)

    line_height = 36
    text_block_height = len(lines) * line_height
    card_height = max(CARD_HEIGHT, text_block_height + PADDING * 2 + 60)

    img = Image.new("RGB", (CARD_WIDTH, card_height), BG_COLOR)
    draw = ImageDraw.Draw(img)

    draw.text((PADDING - 10, PADDING - 20), "\u201c", font=quote_font, fill=QUOTE_MARK_COLOR)

    avatar_cropped = _circle_crop(avatar, AVATAR_SIZE)
    avatar_x = PADDING
    avatar_y = (card_height - AVATAR_SIZE - 30) // 2
    img.paste(avatar_cropped, (avatar_x, avatar_y), avatar_cropped)

    text_x = avatar_x + AVATAR_SIZE + AVATAR_PADDING
    text_y = PADDING + 20

    for line in lines:
        draw.text((text_x, text_y), line, font=text_font, fill=TEXT_COLOR)
        text_y += line_height

    name_y = card_height - PADDING - 30
    draw.text((text_x, name_y), f"~ {username}", font=name_font, fill=NAME_COLOR)

    draw.rectangle([(0, card_height - 4), (CARD_WIDTH, card_height)], fill=(88, 101, 242))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return discord.File(buf, filename="quote.png")


class Quote(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="quote",
        description="Turn a replied-to message into a quote card",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def quote(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        ref = ctx.message.reference
        if ref is None:
            embed = request_embed(ctx=ctx, title="No Message Selected", description=f"{MESSAGE_EMOJIS.failed} Reply to a message to quote it.")
            await send_msg(ctx, embed=embed)
            return

        resolved = ref.resolved
        if resolved is None:
            try:
                resolved = await ctx.channel.fetch_message(ref.message_id)
            except discord.NotFound:
                embed = request_embed(ctx=ctx, title="Message Not Found", description=f"{MESSAGE_EMOJIS.failed} Could not fetch that message.")
                await send_msg(ctx, embed=embed)
                return

        if not isinstance(resolved, discord.Message):
            embed = request_embed(ctx=ctx, title="Message Not Found", description=f"{MESSAGE_EMOJIS.failed} Could not fetch that message.")
            await send_msg(ctx, embed=embed)
            return

        text = resolved.content.strip()
        if not text:
            embed = request_embed(ctx=ctx, title="No Text Content", description=f"{MESSAGE_EMOJIS.failed} That message has no text content to quote.")
            await send_msg(ctx, embed=embed)
            return

        if len(text) > 300:
            text = textwrap.shorten(text, width=300, placeholder="…")

        author = resolved.author
        avatar_url = author.display_avatar.replace(format="png", size=256).url

        try:
            avatar_img = await _fetch_avatar(avatar_url)
        except Exception:
            avatar_img = Image.new("RGBA", (256, 256), (88, 101, 242, 255))

        file = _build_quote_image(
            avatar=avatar_img,
            username=str(author.display_name),
            text=text,
        )

        embed = request_embed(ctx=ctx)
        embed.set_author(
            name=author.display_name,
            icon_url=author.display_avatar.url,
        )
        embed.set_image(url="attachment://quote.png")

        jump_url = resolved.jump_url
        embed.description = f"[Jump to message]({jump_url})"

        await send_msg(
            ctx,
            embed=embed,
            file=file,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Quote(bot))
