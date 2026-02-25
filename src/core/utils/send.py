import discord
from discord.ext import commands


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
            message = await ctx.interaction.followup.send(**kwargs)
        else:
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
