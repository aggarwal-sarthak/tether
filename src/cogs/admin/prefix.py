from __future__ import annotations

from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.prefix import clear_guild_prefix, get_guild_prefix, set_guild_prefix
from src.core.storage.audit import record_audit
from src.core.utils.send import defer_interaction, send_msg


class Prefix(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="prefix",
        invoke_without_command=True,
        description="Manage the server command prefix",
        ignore_extra=False,
    )
    @require_permissions(author=["administrator"])
    async def prefix(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Server Prefix",
        )
        embed.add_field(
            name="Add Prefix",
            value="`prefix add <prefix>`",
            inline=False,
        )
        embed.add_field(
            name="Remove Prefix",
            value="`prefix remove`",
            inline=False,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )

    @prefix.command(
        name="add",
        aliases=["set", "update"],
        description="Set a custom server prefix",
    )
    @require_permissions(author=["administrator"])
    @hybrid_cooldown(1, 10)
    async def add(
        self,
        ctx: commands.Context,
        prefix: str,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        prefix = prefix.strip()
        if not prefix or len(prefix) > 10:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Prefix",
                description=f"{MESSAGE_EMOJIS.failed} Prefix must be 1–10 non-whitespace characters.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        previous = await get_guild_prefix(self.bot, ctx.guild.id)
        await set_guild_prefix(self.bot, ctx.guild.id, prefix)
        self.bot.invalidate_prefix(ctx.guild.id)
        await record_audit(
            self.bot,
            ctx.guild.id,
            setting="prefix",
            action="changed the prefix",
            actor_id=ctx.author.id,
            actor_name=ctx.author.name,
            before=previous or self.bot.default_prefix,
            after=prefix,
            source="discord",
        )

        embed = request_embed(
            ctx=ctx,
            title="Prefix Updated",
            description=f"{MESSAGE_EMOJIS.success} Server prefix set to `{prefix}`",
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )

    @prefix.command(
        name="remove",
        aliases=["delete", "reset", "clear"],
        description="Remove the custom server prefix",
    )
    @require_permissions(author=["administrator"])
    @hybrid_cooldown(1, 10)
    async def remove(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        previous = await get_guild_prefix(self.bot, ctx.guild.id)
        await clear_guild_prefix(self.bot, ctx.guild.id)
        self.bot.invalidate_prefix(ctx.guild.id)
        await record_audit(
            self.bot,
            ctx.guild.id,
            setting="prefix",
            action="reset the prefix",
            actor_id=ctx.author.id,
            actor_name=ctx.author.name,
            before=previous,
            after=self.bot.default_prefix,
            source="discord",
        )

        embed = request_embed(
            ctx=ctx,
            title="Prefix Removed",
            description=f"{MESSAGE_EMOJIS.success} Default prefix has been restored.",
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Prefix(bot))
