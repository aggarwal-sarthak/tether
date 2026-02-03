import discord
from discord.ext import commands


async def send_msg(
    ctx: commands.Context,
    *,
    content: str | None = None,
    embed: discord.Embed | None = None,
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

        if ctx.interaction.response.is_done():
            return await ctx.interaction.followup.send(**kwargs)

        await ctx.interaction.response.send_message(**kwargs)
        return None

    if reply:
        return await ctx.reply(
            content=content,
            embed=embed,
            view=view,
        )

    return await ctx.send(
        content=content,
        embed=embed,
        view=view,
    )
