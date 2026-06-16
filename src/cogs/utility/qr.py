from __future__ import annotations

import io

import discord
import qrcode
from discord.ext import commands
from PIL import Image

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

_MAX_LEN = 900
_QR_SIZE = 10
_BORDER = 4


def _make_qr(text: str) -> bytes:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=_QR_SIZE,
        border=_BORDER,
    )
    qr.add_data(text)
    qr.make(fit=True)

    img: Image.Image = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.read()


class QR(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="qr",
        description="Generate a QR code from any text or URL",
        aliases=["qrcode", "qrgen"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def qr(self, ctx: commands.Context, *, text: str) -> None:
        if len(text) > _MAX_LEN:
            embed = request_embed(
                ctx=ctx,
                title="Too Long",
                description=f"{MESSAGE_EMOJIS.failed} Text must be under {_MAX_LEN} characters.",
            )
            await send_msg(ctx, embed=embed)
            return

        data = _make_qr(text)
        file = discord.File(io.BytesIO(data), filename="qr.png")

        preview = text if len(text) <= 60 else text[:57] + "..."
        embed = request_embed(ctx=ctx, title="QR Code", description=f"`{preview}`")
        embed.set_image(url="attachment://qr.png")

        await send_msg(ctx, embed=embed, file=file)

    @qr.error
    async def qr_error(self, ctx: commands.Context, error: commands.CommandError) -> None:
        if isinstance(error, commands.MissingRequiredArgument):
            embed = request_embed(
                ctx=ctx,
                title="Usage",
                description=(
                    "`qr <text or URL>`\n\n"
                    "**Examples:**\n"
                    "`qr https://discord.gg/yourserver`\n"
                    "`qr Hello World`\n"
                    "`qr WIFI:S:MyNetwork;T:WPA;P:password;;`"
                ),
            )
            await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(QR(bot))
