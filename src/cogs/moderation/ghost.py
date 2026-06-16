from datetime import datetime, timedelta, timezone

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.pagination import SimplePagination

UTC = timezone.utc


class Ghost(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="ghost",
        aliases=["inactive", "unused"],
        invoke_without_command=True,
        description="Find unused or inactive server resources",
        ignore_extra=False,
    )
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 15)
    async def ghost(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Ghost Resources",
        )

        embed.add_field(
            name="Ghost Channels",
            value="`ghost channels [days]`",
            inline=False,
        )
        embed.add_field(
            name="Ghost Roles",
            value="`ghost roles`",
            inline=False,
        )

        await send_msg(ctx, embed=embed)

    @ghost.command(
        name="channels",
        description="List text channels inactive for a number of days",
    )
    @require_permissions(author=["manage_channels"])
    @hybrid_cooldown(1, 15)
    async def ghost_channels(
        self,
        ctx: commands.Context,
        days: int = 30,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        if days <= 0:
            embed = request_embed(ctx=ctx, title="Invalid Input", description=f"{MESSAGE_EMOJIS.failed} Days must be a positive integer.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        now = datetime.now(UTC)
        threshold = now - timedelta(days=days)
        inactive: list[str] = []

        for channel in ctx.guild.text_channels:
            try:
                last_message = None
                async for message in channel.history(limit=1):
                    last_message = message
            except (discord.Forbidden, discord.HTTPException):
                continue

            if last_message is None:
                inactive.append(f"{channel.mention} - never used")
                continue
            if last_message.created_at < threshold:
                delta = (now - last_message.created_at).days
                inactive.append(f"{channel.mention} - last message {delta} days ago")

        if not inactive:
            embed = request_embed(
                ctx=ctx,
                title="Ghost Channels",
                description=f"{MESSAGE_EMOJIS.success} No inactive channels found.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        pages: list[discord.Embed] = []

        for i in range(0, len(inactive), 20):
            chunk = inactive[i : i + 20]
            description = f"Channels inactive for **{days}+ days**:\n\n" + "\n".join(chunk)

            embed = request_embed(
                ctx=ctx,
                title=f"Ghost Channels ({len(inactive)})",
                description=description,
            )

            pages.append(embed)

        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )

    @ghost.command(
        name="roles",
        description="List roles with no members",
    )
    @require_permissions(author=["manage_roles"])
    @hybrid_cooldown(1, 15)
    async def ghost_roles(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        empty_roles = [role for role in ctx.guild.roles if role != ctx.guild.default_role and not role.managed and not role.members]

        if not empty_roles:
            embed = request_embed(
                ctx=ctx,
                title="Ghost Roles",
                description=f"{MESSAGE_EMOJIS.success} No unused roles found.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        pages: list[discord.Embed] = []

        for i in range(0, len(empty_roles), 20):
            chunk = empty_roles[i : i + 20]
            description = "Roles with **zero members**:\n\n" + "\n".join(f"{role.mention} `{role.id}`" for role in chunk)

            embed = request_embed(
                ctx=ctx,
                title=f"Ghost Roles ({len(empty_roles)})",
                description=description,
            )

            pages.append(embed)

        await SimplePagination(pages=pages).start(
            ctx,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Ghost(bot))
