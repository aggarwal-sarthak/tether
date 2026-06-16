import datetime
from collections import OrderedDict

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_SNIPE_MAX = 500


class Snipe(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._snipes: OrderedDict[int, dict[str, object]] = OrderedDict()

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.guild is None:
            return
        if message.author.bot:
            return

        self._snipes[message.channel.id] = {
            "author": message.author,
            "author_id": message.author.id,
            "content": message.content or None,
            "attachments": [a.url for a in message.attachments],
            "created_at": message.created_at,
        }
        if len(self._snipes) > _SNIPE_MAX:
            self._snipes.popitem(last=False)

    @commands.hybrid_command(
        name="snipe",
        description="Show the last deleted message in this channel",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def snipe(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.channel is None:
            return

        data = self._snipes.get(ctx.channel.id)
        if data is None:
            embed = request_embed(
                ctx=ctx,
                title="Nothing to Snipe",
                description=f"{MESSAGE_EMOJIS.failed} No recently deleted messages found in this channel.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        created_at: datetime.datetime = data["created_at"]
        timestamp = int(created_at.timestamp())

        author: discord.User | discord.Member = data["author"]
        author_id: int = data["author_id"]

        embed = request_embed(
            ctx=ctx,
            title="Sniped Message",
            description=data["content"] or "*No content*",
        )

        embed.set_author(
            name=str(author),
            icon_url=author.display_avatar.url,
        )

        embed.add_field(
            name="Channel",
            value=ctx.channel.mention,
            inline=True,
        )

        embed.add_field(
            name="Time",
            value=f"<t:{timestamp}:R>",
            inline=True,
        )

        attachments: list[str] = data["attachments"]
        if attachments:
            embed.add_field(
                name="Attachments",
                value="\n".join(attachments),
                inline=False,
            )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Snipe(bot))
