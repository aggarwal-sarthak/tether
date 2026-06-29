import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.moderation import check_hierarchy
from src.core.utils.send import defer_interaction, send_msg


class Nickname(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="setnick",
        description="Set or reset a member's nickname",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_nicknames"], bot=["manage_nicknames"])
    @hybrid_cooldown(2, 10)
    async def setnick(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        nickname: str | None = None,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        if not await check_hierarchy(ctx, member):
            return

        await member.edit(nick=nickname)

        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} Nickname Updated",
        )
        embed.add_field(
            name="Member",
            value=f"{member} (`{member.id}`)",
            inline=False,
        )
        embed.add_field(
            name="Moderator",
            value=f"{ctx.author} (`{ctx.author.id}`)",
            inline=False,
        )
        embed.add_field(
            name="Nickname",
            value=nickname or "Reset to default",
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Nickname(bot))
