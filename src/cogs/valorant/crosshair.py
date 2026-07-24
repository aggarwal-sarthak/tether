from __future__ import annotations

import asyncio
import io
from dataclasses import dataclass
from typing import Any

import aiohttp
import discord
from discord.ext import commands
from PIL import Image, ImageDraw

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_INNER_DIM_KEYS: frozenset[str] = frozenset({"0t", "0l", "0v", "0o", "0a", "0g"})
_OUTER_DIM_KEYS: frozenset[str] = frozenset({"1t", "1l", "1v", "1o", "1a", "1g"})

BACKGROUNDS: list[tuple[str, str]] = [
    ("Default", "https://www.vcrdb.net/img/bgs/default.webp"),
    ("Green", "https://www.vcrdb.net/img/bgs/green.webp"),
    ("Metal", "https://www.vcrdb.net/img/bgs/metall.webp"),
    ("Blue & Yellow", "https://www.vcrdb.net/img/bgs/blaugelb.webp"),
    ("Yellow", "https://www.vcrdb.net/img/bgs/yellow.webp"),
    ("Orange", "https://www.vcrdb.net/img/bgs/orange.webp"),
    ("Blue", "https://www.vcrdb.net/img/bgs/blue.webp"),
    ("Grass", "https://www.vcrdb.net/img/bgs/grass.webp"),
    ("Sky", "https://www.vcrdb.net/img/bgs/sky.webp"),
]

_COLOR_PRESETS: dict[int, str] = {
    0: "#FFFFFF",
    1: "#00FF00",
    2: "#00FFFF",
    3: "#FFFF00",
    4: "#FF9900",
    5: "#00FFFF",
    6: "#FF69B4",
    7: "#FF0000",
    8: "#FFFFFF",
}

_COLOR_NAMES: dict[int, str] = {
    0: "White",
    1: "Green",
    2: "Cyan",
    3: "Yellow",
    4: "Orange",
    5: "Cyan",
    6: "Pink",
    7: "Red",
    8: "Custom",
}

SCALE = 4
GAP = 4
FIRING_ERROR_PX = 8 * SCALE
_OUTLINE_COLOR = (0, 0, 0, 255)

_Rect = tuple[int, int, int, int, tuple[int, int, int, int]]


def _hex_to_rgba(hex_color: str) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 8:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
    if len(h) == 6:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255
    return 255, 255, 255, 255


def _apply_opacity(
    base: tuple[int, int, int, int], opacity: float
) -> tuple[int, int, int, int]:
    r, g, b, a = base
    return r, g, b, max(0, min(255, int(a * opacity)))


def _px(n: int) -> int:
    return max(SCALE, round(n * 2 * SCALE)) if n else 0


@dataclass
class CrosshairSettings:
    color_index: int = 0
    custom_hex: str = ""

    outline: bool = False
    outline_opacity: float = 0.0
    outline_thickness: int = 1

    center_dot: bool = False
    center_dot_size: int = 2
    center_dot_opacity: float = 1.0

    has_crosshair: bool = True

    override_firing_error: bool = False

    inner_show: bool = False
    inner_thickness: int = 2
    inner_length: int = 6
    inner_vertical_length: int | None = None
    inner_offset: int = 3
    inner_opacity: float = 1.0
    inner_firing_error: bool = False
    inner_firing_error_multiplier: float = 0.0
    inner_movement_error: bool = False
    inner_movement_error_multiplier: float = 1.0

    outer_show: bool = False
    outer_thickness: int = 2
    outer_length: int = 2
    outer_vertical_length: int | None = None
    outer_offset: int = 10
    outer_opacity: float = 1.0
    outer_firing_error: bool = False
    outer_firing_error_multiplier: float = 0.0
    outer_movement_error: bool = False
    outer_movement_error_multiplier: float = 0.0


class CrosshairParseError(ValueError):
    pass


def parse_crosshair_code(code: str) -> CrosshairSettings:
    code = code.strip()
    if not code:
        raise CrosshairParseError("Empty crosshair code.")

    tokens = code.split(";")
    kv: dict[str, Any] = {}
    in_primary = True
    i = 1 if tokens[0].isdigit() else 0

    while i < len(tokens) - 1:
        key = tokens[i]
        val = tokens[i + 1]
        if key in ("P", "A", "S"):
            in_primary = key == "P"
            i += 1
            continue
        if len(key) == 1 and key.isupper():
            in_primary = False
            i += 1
            continue
        if in_primary:
            kv[key] = val
        i += 2

    if not kv:
        i = 1 if tokens[0].isdigit() else 0
        while i < len(tokens) - 1:
            kv[tokens[i]] = tokens[i + 1]
            i += 2

    def _int(k: str, d: int) -> int:
        try:
            return int(kv[k])
        except (KeyError, ValueError):
            return d

    def _float(k: str, d: float) -> float:
        try:
            return float(kv[k])
        except (KeyError, ValueError):
            return d

    def _bool(k: str) -> bool:
        try:
            return int(kv[k]) == 1
        except (KeyError, ValueError):
            return False

    def _int_or_none(k: str) -> int | None:
        try:
            return int(kv[k])
        except (KeyError, ValueError):
            return None

    s = CrosshairSettings()

    s.color_index = _int("c", 0)
    s.custom_hex = kv.get("u", "")

    raw_o = _float("o", 0.0)
    s.outline = "o" in kv and raw_o > 0
    s.outline_opacity = raw_o
    s.outline_thickness = _int("t", 1)

    s.center_dot = _bool("d")
    s.center_dot_size = _int("z", 2)
    s.center_dot_opacity = _float("a", 1.0)
    s.has_crosshair = not _bool("h")

    s.override_firing_error = _bool("b")

    s.inner_thickness = _int("0t", 2)
    s.inner_length = _int("0l", 6)
    s.inner_vertical_length = _int_or_none("0v")
    s.inner_offset = _int("0o", 3)
    s.inner_opacity = _float("0a", 1.0)
    s.inner_show = (
        bool(_INNER_DIM_KEYS & kv.keys())
        and s.has_crosshair
        and s.inner_length > 0
        and s.inner_thickness > 0
    )
    s.inner_firing_error = "0f" not in kv
    s.inner_firing_error_multiplier = _float("0e", 0.0)
    s.inner_movement_error = "0s" not in kv
    s.inner_movement_error_multiplier = _float("0m", 1.0)

    s.outer_thickness = _int("1t", 2)
    s.outer_length = _int("1l", 2)
    s.outer_vertical_length = _int_or_none("1v")
    s.outer_offset = _int("1o", 10)
    s.outer_opacity = _float("1a", 1.0)
    s.outer_show = (
        bool(_OUTER_DIM_KEYS & kv.keys())
        and s.has_crosshair
        and s.outer_length > 0
        and s.outer_thickness > 0
    )
    s.outer_firing_error = "1f" not in kv
    s.outer_firing_error_multiplier = _float("1e", 0.0)
    s.outer_movement_error = "1s" not in kv
    s.outer_movement_error_multiplier = _float("1m", 0.0)

    return s


def _fmt_opacity(v: float) -> str:
    return f"{round(v * 100)}%"


def _fmt_color(s: CrosshairSettings) -> str:
    if s.custom_hex:
        return f"Custom (#{s.custom_hex.lstrip('#')[:6].upper()})"
    return _COLOR_NAMES.get(s.color_index, "White")


def _fmt_length(h_len: int, v_len: int | None) -> str:
    if v_len is None:
        return str(h_len)
    return f"{h_len} (H only)" if v_len == 0 else f"{h_len} (H) / {v_len} (V)"


def _resolve_color(s: CrosshairSettings) -> tuple[int, int, int, int]:
    if s.custom_hex:
        return _hex_to_rgba(s.custom_hex)
    r, g, b, _ = _hex_to_rgba(_COLOR_PRESETS.get(s.color_index, "#FFFFFF"))
    return r, g, b, 255


def build_settings_fields(s: CrosshairSettings) -> list[tuple[str, str, bool]]:
    def status(enabled: bool) -> str:
        return MESSAGE_EMOJIS.success if enabled else MESSAGE_EMOJIS.failed

    fields: list[tuple[str, str, bool]] = []

    general_lines = [
        f"**Crosshair Color:** `{_fmt_color(s)}`",
        f"**Outlines:** {status(s.outline)}",
    ]
    if s.outline:
        general_lines += [
            f"**Outline Opacity:** `{_fmt_opacity(s.outline_opacity)}`",
            f"**Outline Thickness:** `{s.outline_thickness}`",
        ]
    general_lines += [
        f"**Center Dot:** {status(s.center_dot)}",
    ]
    if s.center_dot:
        general_lines += [
            f"**Center Dot Opacity:** `{_fmt_opacity(s.center_dot_opacity)}`",
            f"**Center Dot Thickness:** `{s.center_dot_size}`",
        ]
    general_lines.append(
        f"**Override Firing Error Offset With Crosshair Offset:** {status(s.override_firing_error)}"
    )
    fields.append(("General", "\n".join(general_lines), False))

    if s.inner_show:
        fields.append(
            (
                "Inner Lines",
                "\n".join(
                    [
                        f"**Show Inner Lines:** {status(True)}",
                        f"**Inner Line Opacity:** `{_fmt_opacity(s.inner_opacity)}`",
                        f"**Inner Line Length:** `{_fmt_length(s.inner_length, s.inner_vertical_length)}`",
                        f"**Inner Line Thickness:** `{s.inner_thickness}`",
                        f"**Inner Line Offset:** `{s.inner_offset}`",
                        f"**Movement Error:** {status(s.inner_movement_error)}",
                        f"**Movement Error Multiplier:** `{s.inner_movement_error_multiplier}`",
                        f"**Firing Error:** {status(s.inner_firing_error)}",
                        f"**Firing Error Multiplier:** `{s.inner_firing_error_multiplier}`",
                    ]
                ),
                False,
            )
        )

    if s.outer_show:
        fields.append(
            (
                "Outer Lines",
                "\n".join(
                    [
                        f"**Show Outer Lines:** {status(True)}",
                        f"**Outer Line Opacity:** `{_fmt_opacity(s.outer_opacity)}`",
                        f"**Outer Line Length:** `{_fmt_length(s.outer_length, s.outer_vertical_length)}`",
                        f"**Outer Line Thickness:** `{s.outer_thickness}`",
                        f"**Outer Line Offset:** `{s.outer_offset}`",
                        f"**Movement Error:** {status(s.outer_movement_error)}",
                        f"**Movement Error Multiplier:** `{s.outer_movement_error_multiplier}`",
                        f"**Firing Error:** {status(s.outer_firing_error)}",
                        f"**Firing Error Multiplier:** `{s.outer_firing_error_multiplier}`",
                    ]
                ),
                False,
            )
        )

    return fields


def _build_line_rects(
    cx: int,
    cy: int,
    thickness: int,
    h_length: int,
    v_length: int | None,
    offset: int,
    color: tuple[int, int, int, int],
    extra_offset_px: int = 0,
) -> list[_Rect]:
    if thickness <= 0 or h_length <= 0:
        return []

    t = _px(thickness)
    half_t = t // 2
    off = _px(offset) + extra_offset_px
    hl = _px(h_length)
    vl = hl if v_length is None else _px(v_length)

    rects: list[_Rect] = []
    if hl > 0:
        rects.append((cx + off, cy - half_t, cx + off + hl, cy + half_t, color))
        rects.append((cx - off - hl, cy - half_t, cx - off, cy + half_t, color))
    if vl > 0:
        rects.append((cx - half_t, cy + off, cx + half_t, cy + off + vl, color))
        rects.append((cx - half_t, cy - off - vl, cx + half_t, cy - off, color))
    return rects


def _draw_rects(draw: ImageDraw.ImageDraw, rects: list[_Rect]) -> None:
    for x0, y0, x1, y1, fill in rects:
        if fill[3] > 0:
            draw.rectangle([x0, y0, x1, y1], fill=fill)


def _draw_outlines(
    draw: ImageDraw.ImageDraw,
    rects: list[_Rect],
    border: int,
    outline_rgba: tuple[int, int, int, int],
) -> None:
    for x0, y0, x1, y1, _ in rects:
        draw.rectangle(
            [x0 - border, y0 - border, x1 + border, y1 + border], fill=outline_rgba
        )
        draw.rectangle([x0, y0, x1, y1], fill=(0, 0, 0, 0))


def render_crosshair_on_image(bg_img: Image.Image, s: CrosshairSettings) -> Image.Image:
    bg = bg_img.convert("RGBA")
    cell_w, cell_h = bg.size
    W, H = cell_w * SCALE, cell_h * SCALE
    cx, cy = W // 2, H // 2

    base_color = _resolve_color(s)
    inner_color = _apply_opacity(base_color, s.inner_opacity)
    outer_color = _apply_opacity(base_color, s.outer_opacity)
    dot_color = _apply_opacity(base_color, s.center_dot_opacity)
    outline_rgba = _apply_opacity(_OUTLINE_COLOR, s.outline_opacity)
    border = max(2 * SCALE, s.outline_thickness * 2 * SCALE)

    inner_rects = (
        _build_line_rects(
            cx,
            cy,
            s.inner_thickness,
            s.inner_length,
            s.inner_vertical_length,
            s.inner_offset,
            inner_color,
            FIRING_ERROR_PX if s.inner_firing_error else 0,
        )
        if s.inner_show
        else []
    )
    outer_rects = (
        _build_line_rects(
            cx,
            cy,
            s.outer_thickness,
            s.outer_length,
            s.outer_vertical_length,
            s.outer_offset,
            outer_color,
            FIRING_ERROR_PX if s.outer_firing_error else 0,
        )
        if s.outer_show
        else []
    )

    dot_rects: list[_Rect] = []
    if s.center_dot:
        dot_r = max(SCALE, round(s.center_dot_size * 2 * SCALE) // 2)
        dot_rects.append((cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r, dot_color))

    fill_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fill_draw = ImageDraw.Draw(fill_layer)
    _draw_rects(fill_draw, inner_rects + outer_rects + dot_rects)

    outline_inner_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    outline_outer_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    outline_dot_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    if s.outline:
        _draw_outlines(
            ImageDraw.Draw(outline_inner_layer), inner_rects, border, outline_rgba
        )
        _draw_outlines(
            ImageDraw.Draw(outline_outer_layer), outer_rects, border, outline_rgba
        )
        _draw_outlines(
            ImageDraw.Draw(outline_dot_layer), dot_rects, border, outline_rgba
        )

    result = bg.copy()
    for layer in (
        fill_layer,
        outline_inner_layer,
        outline_outer_layer,
        outline_dot_layer,
    ):
        layer = layer.resize((cell_w, cell_h), Image.LANCZOS)
        result.paste(layer, (0, 0), layer)

    return result.convert("RGB")


def build_grid(cell_images: list[Image.Image]) -> Image.Image:
    cols, rows = 3, 3
    cell_w, cell_h = cell_images[0].size
    grid_w = cols * cell_w + (cols - 1) * GAP
    grid_h = rows * cell_h + (rows - 1) * GAP
    grid = Image.new("RGB", (grid_w, grid_h), (20, 20, 20))

    for idx, img in enumerate(cell_images):
        col, row = idx % cols, idx // cols
        grid.paste(img, (col * (cell_w + GAP), row * (cell_h + GAP)))

    return grid


async def _fetch_image(session: aiohttp.ClientSession, url: str) -> Image.Image:
    async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
        resp.raise_for_status()
        return Image.open(io.BytesIO(await resp.read()))


_bg_images_cache: list[Image.Image] | None = None
_bg_images_lock: asyncio.Lock | None = None


async def _get_bg_images() -> list[Image.Image]:
    global _bg_images_cache
    assert (
        _bg_images_lock is not None
    ), "_bg_images_lock not initialized - call from cog_load first"
    async with _bg_images_lock:
        if _bg_images_cache is not None:
            return _bg_images_cache
        async with aiohttp.ClientSession() as session:
            images = list(
                await asyncio.gather(
                    *[_fetch_image(session, url) for _, url in BACKGROUNDS]
                )
            )
        _bg_images_cache = images
        return _bg_images_cache


async def build_crosshair_grid(code: str) -> tuple[io.BytesIO, CrosshairSettings]:
    settings = parse_crosshair_code(code)

    bg_images = await _get_bg_images()

    cells = await asyncio.get_running_loop().run_in_executor(
        None, lambda: [render_crosshair_on_image(bg, settings) for bg in bg_images]
    )

    grid = build_grid(cells)
    buf = io.BytesIO()
    grid.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf, settings


class VCrosshair(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        global _bg_images_lock
        if _bg_images_lock is None:
            _bg_images_lock = asyncio.Lock()

    @commands.hybrid_command(
        name="vcrosshair",
        description="Preview a Valorant crosshair code across 9 backgrounds",
        aliases=["vch"],
        ignore_extra=False,
    )
    @hybrid_cooldown(1, 15)
    async def vcrosshair(self, ctx: commands.Context, *, code: str) -> None:
        await defer_interaction(ctx)

        try:
            grid_buf, settings = await build_crosshair_grid(code)
        except CrosshairParseError as exc:
            embed = request_embed(ctx=ctx, title="Invalid Code")
            embed.description = str(exc)
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return
        except Exception:
            embed = request_embed(ctx=ctx, title="Error")
            embed.description = (
                "Failed to fetch backgrounds or render the crosshair. Try again later."
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        file = discord.File(grid_buf, filename="crosshair.png")
        embed = request_embed(ctx=ctx, title="Crosshair Preview")
        for name, value, inline in build_settings_fields(settings):
            embed.add_field(name=name, value=value, inline=inline)
        embed.set_image(url="attachment://crosshair.png")
        await send_msg(ctx, embed=embed, file=file)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VCrosshair(bot))
