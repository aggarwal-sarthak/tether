import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg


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
        await defer_interaction(ctx)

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
                        )
                        embed.add_field(name="User", value=target.mention, inline=True)
                        embed.add_field(name="Channel", value=channel.mention, inline=True)
                        embed.add_field(name="Date", value=f"<t:{int(message.created_at.timestamp())}:F>", inline=False)
                        embed.add_field(name="Jump", value=f"[Go to message]({message.jump_url})", inline=False)
                        await send_msg(ctx, embed=embed)
                        return
            except (discord.Forbidden, discord.HTTPException):
                continue

        embed = request_embed(
            ctx=ctx,
            title="First Message",
            description=f"{MESSAGE_EMOJIS.failed} No messages found for this user in any accessible channel.",
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(FirstMessage(bot))
