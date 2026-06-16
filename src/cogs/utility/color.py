from __future__ import annotations

import io
import re

import discord
from discord.ext import commands
from PIL import Image, ImageDraw

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_SWATCH_SIZE = 200
_BORDER      = 6


def _parse_color(value: str) -> tuple[int, int, int] | None:
    value = value.strip()

    # hex
    m = _HEX_RE.match(value)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = h[0] * 2 + h[1] * 2 + h[2] * 2
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

    # rgb(r, g, b)
    rgb_m = re.match(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", value, re.I)
    if rgb_m:
        r, g, b = int(rgb_m.group(1)), int(rgb_m.group(2)), int(rgb_m.group(3))
        if all(0 <= v <= 255 for v in (r, g, b)):
            return r, g, b

    # bare "r g b" or "r,g,b"
    parts = re.split(r"[\s,]+", value)
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        r, g, b = int(parts[0]), int(parts[1]), int(parts[2])
        if all(0 <= v <= 255 for v in (r, g, b)):
            return r, g, b

    return None


def _luminance(r: int, g: int, b: int) -> float:
    def c(x: int) -> float:
        v = x / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)


def _contrast_color(r: int, g: int, b: int) -> tuple[int, int, int]:
    return (0, 0, 0) if _luminance(r, g, b) > 0.179 else (255, 255, 255)


def _rgb_to_hsv(r: int, g: int, b: int) -> tuple[float, float, float]:
    rf, gf, bf = r / 255, g / 255, b / 255
    cmax, cmin = max(rf, gf, bf), min(rf, gf, bf)
    delta = cmax - cmin
    if delta == 0:
        h = 0.0
    elif cmax == rf:
        h = 60 * (((gf - bf) / delta) % 6)
    elif cmax == gf:
        h = 60 * (((bf - rf) / delta) + 2)
    else:
        h = 60 * (((rf - gf) / delta) + 4)
    s = 0.0 if cmax == 0 else delta / cmax
    return round(h, 1), round(s * 100, 1), round(cmax * 100, 1)


def _make_swatch(r: int, g: int, b: int) -> bytes:
    size = _SWATCH_SIZE
    img = Image.new("RGB", (size, size), (r, g, b))
    draw = ImageDraw.Draw(img)
    bw = _BORDER
    border_col = _contrast_color(r, g, b) + (60,)
    border_img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border_img)
    bd.rectangle([0, 0, size - 1, size - 1], outline=border_col, width=bw)
    img = img.convert("RGBA")
    img = Image.alpha_composite(img, border_img)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    buf.seek(0)
    return buf.read()


class Color(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="color",
        description="Preview a color by hex or RGB value",
        aliases=["colour", "hex", "rgb"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def color(self, ctx: commands.Context, *, value: str) -> None:
        parsed = _parse_color(value)
        if parsed is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Color",
                description=(
                    f"{MESSAGE_EMOJIS.failed} That color format is not recognized.\n\n"
                    "**Accepted formats:**\n"
                    "`#ff6600`  `ff6600`  `#f60`\n"
                    "`rgb(255, 102, 0)`  `255 102 0`"
                ),
            )
            await send_msg(ctx, embed=embed)
            return

        r, g, b = parsed
        hex_str = f"#{r:02X}{g:02X}{b:02X}"
        h, s, v = _rgb_to_hsv(r, g, b)
        disc_color = discord.Color.from_rgb(r, g, b)

        swatch = _make_swatch(r, g, b)
        file = discord.File(io.BytesIO(swatch), filename="color.png")

        embed = request_embed(ctx=ctx, title=hex_str, color=disc_color)
        embed.add_field(name="HEX", value=f"`{hex_str}`", inline=True)
        embed.add_field(name="RGB", value=f"`{r}, {g}, {b}`", inline=True)
        embed.add_field(name="HSV", value=f"`{h}°, {s}%, {v}%`", inline=True)
        embed.set_image(url="attachment://color.png")

        await send_msg(ctx, embed=embed, file=file)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Color(bot))
