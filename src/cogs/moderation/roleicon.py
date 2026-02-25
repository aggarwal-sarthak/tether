from __future__ import annotations

import aiohttp
import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class RoleIcon(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="roleicon",
        description="Set the icon of a role",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_roles"], bot=["manage_roles"])
    @hybrid_cooldown(2, 10)
    async def roleicon(
        self,
        ctx: commands.Context,
        role: discord.Role,
        emoji: str,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        if role.managed:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Role",
                description="You cannot edit managed roles.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        if role >= ctx.guild.me.top_role:
            embed = request_embed(
                ctx=ctx,
                title="Hierarchy Error",
                description="That role is higher than my highest role.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        display_icon = None

        custom_emoji = discord.utils.get(ctx.guild.emojis, name=emoji)

        if custom_emoji is None:
            try:
                parsed = await commands.PartialEmojiConverter().convert(ctx, emoji)
            except commands.BadArgument:
                parsed = None

            if isinstance(parsed, discord.PartialEmoji) and parsed.id:
                custom_emoji = ctx.guild.get_emoji(parsed.id)

        if custom_emoji:
            async with aiohttp.ClientSession() as session, session.get(custom_emoji.url) as resp:
                display_icon = await resp.read()
        else:
            display_icon = emoji

        try:
            await role.edit(display_icon=display_icon)
        except discord.HTTPException:
            embed = request_embed(
                ctx=ctx,
                title="Failed",
                description="Could not set role icon. Make sure the server has role icons enabled.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        embed = request_embed(
            ctx=ctx,
            title="Role Icon Updated",
        )
        embed.add_field(
            name="Role",
            value=f"{role.mention} (`{role.id}`)",
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


# async def setup(bot: commands.Bot) -> None:
#     await bot.add_cog(RoleIcon(bot))
