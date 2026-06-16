import datetime
from collections import OrderedDict

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg

_EDITSNIPE_MAX = 500


class EditSnipe(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._edits: OrderedDict[int, dict[str, object]] = OrderedDict()

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if before.guild is None:
            return
        if before.author.bot:
            return
        if before.content == after.content:
            return

        self._edits[before.channel.id] = {
            "author": before.author,
            "author_id": before.author.id,
            "before": before.content or None,
            "after": after.content or None,
            "edited_at": after.edited_at or datetime.datetime.now(datetime.timezone.utc),
            "jump_url": after.jump_url,
        }
        if len(self._edits) > _EDITSNIPE_MAX:
            self._edits.popitem(last=False)

    @commands.hybrid_command(
        name="editsnipe",
        aliases=["esnipe", "es"],
        description="Show the last edited message in this channel",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def editsnipe(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        data = self._edits.get(ctx.channel.id)
        if data is None:
            embed = request_embed(
                ctx=ctx,
                title="Nothing to Snipe",
                description=f"{MESSAGE_EMOJIS.failed} No recently edited messages found in this channel.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        edited_at: datetime.datetime = data["edited_at"]
        timestamp = int(edited_at.timestamp())

        author: discord.User | discord.Member = data["author"]
        author_id: int = data["author_id"]

        embed = request_embed(
            ctx=ctx,
            title="Edit Sniped",
        )

        embed.set_author(
            name=str(author),
            icon_url=author.display_avatar.url,
        )

        embed.add_field(
            name="Before",
            value=data["before"] or "*No content*",
            inline=False,
        )

        embed.add_field(
            name="After",
            value=data["after"] or "*No content*",
            inline=False,
        )

        embed.add_field(
            name="Edited",
            value=f"<t:{timestamp}:R>",
            inline=True,
        )

        embed.add_field(
            name="Channel",
            value=ctx.channel.mention,
            inline=True,
        )

        embed.add_field(
            name="Jump",
            value=f"[Message]({data['jump_url']})",
            inline=True,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(EditSnipe(bot))
