import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class ChannelVisibility(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="hide",
        description="Hide one or more channels",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(2, 10)
    async def hide(
        self,
        ctx: commands.Context,
        channels: commands.Greedy[discord.TextChannel],
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        targets = channels or [ctx.channel]

        success = []
        failed = []

        everyone = ctx.guild.default_role

        for channel in targets:
            try:
                overwrite = channel.overwrites_for(everyone)
                overwrite.view_channel = False
                await channel.set_permissions(everyone, overwrite=overwrite)
                success.append(channel.mention)
            except discord.Forbidden:
                failed.append(channel.mention)

        embed = request_embed(
            ctx=ctx,
            title="Channels Hidden",
        )

        if success:
            embed.add_field(
                name="Hidden",
                value=", ".join(success),
                inline=False,
            )

        if failed:
            embed.add_field(
                name="Failed",
                value=", ".join(failed),
                inline=False,
            )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )

    @commands.hybrid_command(
        name="unhide",
        description="Unhide one or more channels",
    )
    @require_permissions(author=["manage_channels"], bot=["manage_channels"])
    @hybrid_cooldown(2, 10)
    async def unhide(
        self,
        ctx: commands.Context,
        channels: commands.Greedy[discord.TextChannel],
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        targets = channels or [ctx.channel]

        success = []
        failed = []

        everyone = ctx.guild.default_role

        for channel in targets:
            try:
                overwrite = channel.overwrites_for(everyone)
                overwrite.view_channel = None
                await channel.set_permissions(everyone, overwrite=overwrite)
                success.append(channel.mention)
            except discord.Forbidden:
                failed.append(channel.mention)

        embed = request_embed(
            ctx=ctx,
            title="Channels Unhidden",
        )

        if success:
            embed.add_field(
                name="Unhidden",
                value=", ".join(success),
                inline=False,
            )

        if failed:
            embed.add_field(
                name="Failed",
                value=", ".join(failed),
                inline=False,
            )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ChannelVisibility(bot))
