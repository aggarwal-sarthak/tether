import discord
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg


class FirstMessage(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="firstmsg",
        aliases=["firstmessage", "first"],
        description="Show the first message sent by a user in this server",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 30)
    async def firstmsg(
        self,
        ctx: commands.Context,
        member: discord.Member | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        target = member or ctx.author

        for channel in ctx.guild.text_channels:
            if not channel.permissions_for(ctx.guild.me).read_message_history:
                continue

            try:
                async for message in channel.history(
                    oldest_first=True,
                    limit=None,
                ):
                    if message.author.id == target.id:
                        embed = request_embed(
                            ctx=ctx,
                            title="First Message",
                            description=(
                                f"User . {target.mention}\n"
                                f"Channel . {channel.mention}\n"
                                f"Date . <t:{int(message.created_at.timestamp())}:F>\n\n"
                                f"[Jump to Message]({message.jump_url})"
                            ),
                        )
                        await send_msg(ctx, embed=embed)
                        return
            except discord.Forbidden:
                continue

        embed = request_embed(
            ctx=ctx,
            title="First Message",
            description="No message found for this user in this server",
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(FirstMessage(bot))
