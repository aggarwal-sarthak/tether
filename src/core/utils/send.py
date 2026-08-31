import contextlib
import logging

import discord
from discord.ext import commands

log = logging.getLogger(__name__)


async def defer_interaction(
    ctx: commands.Context,
    *,
    ephemeral: bool = True,
) -> None:
    if ctx.interaction and not ctx.interaction.response.is_done():
        with contextlib.suppress(discord.NotFound, discord.HTTPException):
            await ctx.interaction.response.defer(thinking=True, ephemeral=ephemeral)


async def send_msg(
    ctx: commands.Context,
    *,
    content: str | None = None,
    embed: discord.Embed | None = None,
    file: discord.File | None = None,
    view: discord.ui.View | None = None,
    ephemeral: bool = True,
    reply: bool = True,
) -> discord.Message | None:
    if ctx.interaction is not None:
        kwargs = {
            "content": content,
            "embed": embed,
            "ephemeral": ephemeral,
        }

        if view is not None:
            kwargs["view"] = view

        if file is not None:
            kwargs["file"] = file

        if ctx.interaction.response.is_done():
            try:
                return await ctx.interaction.followup.send(**kwargs)
            except discord.HTTPException as exc:
                log.warning("send_msg: followup failed, falling back: %s", exc)

            # Last resort, so it must not raise. A slash command can be run in a
            # channel the bot cannot post in (interactions go over the webhook,
            # channel.send does not), which returns 403/50001 Missing Access.
            # Letting that escape turns "couldn't notify the user" into a
            # CommandInvokeError for whatever command called us.
            if ctx.channel and isinstance(ctx.channel, discord.abc.Messageable):
                kwargs.pop("ephemeral", None)
                try:
                    return await ctx.channel.send(**kwargs)
                except discord.HTTPException as exc:
                    log.warning(
                        "send_msg: channel fallback failed in %s: %s",
                        getattr(ctx.channel, "id", "?"),
                        exc,
                    )
            return None
        await ctx.interaction.response.send_message(**kwargs)
        message = await ctx.interaction.original_response()

        return message

    kwargs = {
        "content": content,
        "embed": embed,
        "view": view,
    }

    if file is not None:
        kwargs["file"] = file

    if reply:
        return await ctx.reply(**kwargs)

    return await ctx.send(**kwargs)
