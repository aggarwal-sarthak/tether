import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class ChannelInfo(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="channelinfo",
        aliases=["cinfo", "channel"],
        description="Show information about a channel",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def channelinfo(
        self,
        ctx: commands.Context,
        channel: discord.abc.GuildChannel | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        channel = channel or ctx.channel

        created_at = channel.created_at
        created_ts = int(created_at.timestamp()) if created_at else None

        embed = request_embed(
            ctx=ctx,
            title="Channel Information",
        )

        embed.add_field(
            name="Name",
            value=f"`{channel.name}`",
            inline=True,
        )
        embed.add_field(
            name="ID",
            value=f"`{channel.id}`",
            inline=True,
        )
        embed.add_field(
            name="Type",
            value=f"`{channel.type}`",
            inline=True,
        )

        if created_ts:
            embed.add_field(
                name="Created",
                value=f"<t:{created_ts}:F>\n<t:{created_ts}:R>",
                inline=False,
            )

        if isinstance(channel, discord.TextChannel):
            embed.add_field(
                name="Category",
                value=f"`{channel.category.name}`" if channel.category else "`None`",
                inline=True,
            )
            embed.add_field(
                name="NSFW",
                value="Yes" if channel.is_nsfw() else "No",
                inline=True,
            )
            embed.add_field(
                name="Slowmode",
                value=f"`{channel.slowmode_delay}s`",
                inline=True,
            )
            embed.add_field(
                name="Topic",
                value=channel.topic or "`None`",
                inline=False,
            )

        if isinstance(channel, discord.VoiceChannel | discord.StageChannel):
            embed.add_field(
                name="Bitrate",
                value=f"`{channel.bitrate // 1000} kbps`",
                inline=True,
            )
            embed.add_field(
                name="User Limit",
                value=f"`{channel.user_limit or '∞'}`",
                inline=True,
            )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ChannelInfo(bot))
