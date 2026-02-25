import asyncio
import contextlib
import io
import textwrap
import traceback
from typing import Any

import discord
from discord.ext import commands

from src.config.env import OWNER_IDS
from src.core.checks.permissions import require_permissions
from src.core.utils.send import send_msg

MAX_OUTPUT = 1900


class Eval(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._last_result: Any | None = None

    @commands.hybrid_command(
        name="eval",
        description="Evaluate Python code (developer only)",
        ignore_extra=False,
    )
    @require_permissions()
    async def eval(
        self,
        ctx: commands.Context,
        *,
        code: str,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.author.id not in OWNER_IDS:
            return

        env: dict[str, Any] = {
            "bot": self.bot,
            "ctx": ctx,
            "discord": discord,
            "asyncio": asyncio,
            "_": self._last_result,
        }

        env.update(globals())

        code = code.strip("` \n")
        code = textwrap.indent(code, "    ")

        body = f"async def _eval():\n{code}"

        stdout = io.StringIO()

        try:
            exec(body, env)
            func = env["_eval"]

            with contextlib.redirect_stdout(stdout):
                result = await func()

        except Exception:
            output = stdout.getvalue()
            error = traceback.format_exc()

            content = f"```py\n{output}{error}\n```"
            await send_msg(ctx, content=self._truncate(content))
            return

        output = stdout.getvalue()
        self._last_result = result

        if result is None and not output:
            await send_msg(ctx, content="`No output`")
            return

        if result is None:
            content = f"```py\n{output}\n```"
            await send_msg(ctx, content=self._truncate(content))
            return

        content = f"```py\n{output}{result!r}\n```"
        await send_msg(ctx, content=self._truncate(content))

    def _truncate(self, text: str) -> str:
        if len(text) <= MAX_OUTPUT:
            return text
        return text[: MAX_OUTPUT - 10] + "\n...truncated```"


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Eval(bot))
