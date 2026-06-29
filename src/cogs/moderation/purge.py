import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg


class Purge(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="purge",
        invoke_without_command=True,
        description="Delete messages from the current channel",
    )
    @require_permissions(author=["manage_messages"], bot=["manage_messages"])
    @hybrid_cooldown(1, 10)
    async def purge(
        self,
        ctx: commands.Context,
        member: discord.Member | None = None,
        amount: commands.Range[int, 1, 100] | None = None,
    ) -> None:
        await defer_interaction(ctx)
        if amount is None and member is None:
            embed = request_embed(
                ctx=ctx,
                title="Purge Commands",
            )
            embed.add_field(name="Messages", value="`purge <amount>`", inline=False)
            embed.add_field(name="User", value="`purge @user <amount>`", inline=False)
            embed.add_field(name="Bots", value="`purge bots <amount>`", inline=False)
            embed.add_field(name="Humans", value="`purge humans <amount>`", inline=False)
            embed.add_field(name="Embeds", value="`purge embeds <amount>`", inline=False)
            embed.add_field(name="Images", value="`purge images <amount>`", inline=False)

            await send_msg(ctx, embed=embed)
            return

        if member is not None and amount is None:
            await send_msg(ctx, content="Please provide an amount to delete.", ephemeral=True)
            return

        if member is not None:
            await self._purge(ctx, amount, lambda m: not m.pinned and m.author.id == member.id)
        else:
            await self._purge(ctx, amount, lambda m: not m.pinned)

    @purge.command(name="bots", description="Delete bot messages")
    @require_permissions(author=["manage_messages"], bot=["manage_messages"])
    @hybrid_cooldown(1, 10)
    async def bots(
        self,
        ctx: commands.Context,
        amount: commands.Range[int, 1, 100],
    ) -> None:
        await defer_interaction(ctx)

        await self._purge(ctx, amount, lambda m: not m.pinned and m.author.bot)

    @purge.command(name="humans", description="Delete human messages")
    @require_permissions(author=["manage_messages"], bot=["manage_messages"])
    @hybrid_cooldown(1, 10)
    async def humans(
        self,
        ctx: commands.Context,
        amount: commands.Range[int, 1, 100],
    ) -> None:
        await defer_interaction(ctx)

        await self._purge(ctx, amount, lambda m: not m.pinned and not m.author.bot)

    @purge.command(name="embeds", description="Delete embed messages")
    @require_permissions(author=["manage_messages"], bot=["manage_messages"])
    @hybrid_cooldown(1, 10)
    async def embeds(
        self,
        ctx: commands.Context,
        amount: commands.Range[int, 1, 100],
    ) -> None:
        await defer_interaction(ctx)

        await self._purge(ctx, amount, lambda m: not m.pinned and bool(m.embeds))

    @purge.command(name="images", description="Delete image messages")
    @require_permissions(author=["manage_messages"], bot=["manage_messages"])
    @hybrid_cooldown(1, 10)
    async def images(
        self,
        ctx: commands.Context,
        amount: commands.Range[int, 1, 100],
    ) -> None:
        await defer_interaction(ctx)

        extensions = (".jpg", ".jpeg", ".png", ".webp", ".gif")
        await self._purge(
            ctx,
            amount,
            lambda m: not m.pinned and (bool(m.attachments) or any(ext in m.content.lower() for ext in extensions)),
        )

    async def _purge(
        self,
        ctx: commands.Context,
        amount: int,
        check,
    ) -> None:
        if ctx.guild is None:
            return

        deleted = await ctx.channel.purge(
            limit=amount + 1,
            check=check,
            reason=f"Purged by {ctx.author} ({ctx.author.id})",
        )

        embed = request_embed(
            ctx=ctx,
            title="Purge Complete",
            description=f"{MESSAGE_EMOJIS.success} Deleted **{len(deleted) - 1}** messages.",
        )

        await send_msg(
            ctx,
            embed=embed,
            reply=False,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Purge(bot))
