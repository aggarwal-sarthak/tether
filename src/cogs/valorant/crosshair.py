from __future__ import annotations

import asyncio
import io

import aiohttp
import discord
from discord.ext import commands
from PIL import Image

from src.core.checks.cooldown import hybrid_cooldown
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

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

GAP = 4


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


def place_crosshair(bg_img: Image.Image, crosshair: Image.Image) -> Image.Image:
    cell = bg_img.convert("RGBA")
    mark = crosshair.crop(crosshair.getchannel("A").getbbox() or (0, 0, *crosshair.size))
    mark.thumbnail(cell.size)
    cell.paste(mark, ((cell.width - mark.width) // 2, (cell.height - mark.height) // 2), mark)
    return cell.convert("RGB")


async def build_crosshair_image(png: bytes) -> io.BytesIO:
    crosshair = Image.open(io.BytesIO(png)).convert("RGBA")
    if crosshair.getchannel("A").getextrema()[0] == 255:
        return io.BytesIO(png)

    bg_images = await _get_bg_images()
    grid = await asyncio.get_running_loop().run_in_executor(
        None, lambda: build_grid([place_crosshair(bg, crosshair) for bg in bg_images])
    )
    buf = io.BytesIO()
    grid.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf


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

        code = code.strip()
        png = await self.bot.henrik.get_crosshair_image(code)
        if png is None:
            embed = request_embed(ctx=ctx, title="Crosshair Unavailable")
            embed.description = "Could not generate this crosshair. Check that the code is valid, or try again later."
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        try:
            grid_buf = await build_crosshair_image(png)
        except Exception:
            embed = request_embed(ctx=ctx, title="Error")
            embed.description = (
                "Failed to fetch backgrounds or render the crosshair. Try again later."
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        file = discord.File(grid_buf, filename="crosshair.png")
        embed = request_embed(ctx=ctx, title="Crosshair Preview", description=f"```{code}```")
        embed.set_image(url="attachment://crosshair.png")
        await send_msg(ctx, embed=embed, file=file)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VCrosshair(bot))
