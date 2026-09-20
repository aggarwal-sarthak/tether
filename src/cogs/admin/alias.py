from __future__ import annotations

from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.alias import get_guild_aliases, remove_guild_alias, set_guild_alias
from src.core.storage.audit import record_audit
from src.core.utils.send import defer_interaction, send_msg

_MAX_ALIAS_NAME = 32
_MAX_ALIAS_TARGET = 200


class Alias(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="alias",
        invoke_without_command=True,
        cooldown_after_parsing=True,
        ignore_extra=False,
    )
    @require_permissions(author=["manage_guild"])
    async def alias(self, ctx: commands.Context) -> None:
        embed = request_embed(ctx=ctx, title="Alias Commands")
        embed.add_field(name="Add", value="`alias add <name> <command>`", inline=False)
        embed.add_field(name="Remove", value="`alias remove <name>`", inline=False)
        embed.add_field(name="List", value="`alias list`", inline=False)
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @alias.command(name="add")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 10)
    async def add(
        self,
        ctx: commands.Context,
        name: str,
        *,
        target: str,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        name = name.lower()

        if " " in name:
            embed = request_embed(
                ctx=ctx,
                title="Alias Creation Failed",
                description=f"{MESSAGE_EMOJIS.failed} Alias name cannot contain spaces.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        if len(name) > _MAX_ALIAS_NAME:
            embed = request_embed(
                ctx=ctx,
                title="Alias Creation Failed",
                description=f"{MESSAGE_EMOJIS.failed} Alias name must be {_MAX_ALIAS_NAME} characters or fewer.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        target = target.strip()
        target_parts = target.split()

        if not target_parts:
            embed = request_embed(
                ctx=ctx,
                title="Alias Creation Failed",
                description=f"{MESSAGE_EMOJIS.failed} Alias target cannot be empty.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        if len(target) > _MAX_ALIAS_TARGET:
            embed = request_embed(
                ctx=ctx,
                title="Alias Creation Failed",
                description=f"{MESSAGE_EMOJIS.failed} Alias target must be {_MAX_ALIAS_TARGET} characters or fewer.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        if ctx.bot.get_command(name):
            embed = request_embed(
                ctx=ctx,
                title="Alias Creation Failed",
                description=f"{MESSAGE_EMOJIS.failed} `{name}` conflicts with an existing command.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        base_command = target_parts[0]
        if ctx.bot.get_command(base_command) is None:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Target Command",
                description=f"{MESSAGE_EMOJIS.failed} `{base_command}` does not exist.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        existing = (await get_guild_aliases(self.bot, ctx.guild.id)).get(name)
        await set_guild_alias(self.bot, ctx.guild.id, name, target)
        self.bot.invalidate_aliases(ctx.guild.id)
        await record_audit(
            self.bot,
            ctx.guild.id,
            setting="alias",
            action="updated" if existing else "created",
            detail=f"the alias /{name}",
            actor_id=ctx.author.id,
            actor_name=ctx.author.name,
            before=existing,
            after=target if existing else None,
            source="discord",
        )

        embed = request_embed(
            ctx=ctx,
            title="Alias Added",
            description=f"{MESSAGE_EMOJIS.success} `{name}` → `{target}`",
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @alias.command(name="remove")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 10)
    async def remove(
        self,
        ctx: commands.Context,
        name: str,
    ) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        name = name.lower()
        existing = (await get_guild_aliases(self.bot, ctx.guild.id)).get(name)
        removed = await remove_guild_alias(self.bot, ctx.guild.id, name)
        if removed:
            await record_audit(
                self.bot,
                ctx.guild.id,
                setting="alias",
                action="removed",
                detail=f"the alias /{name}",
                actor_id=ctx.author.id,
                actor_name=ctx.author.name,
                before=existing,
                source="discord",
            )

        if not removed:
            embed = request_embed(
                ctx=ctx,
                title="Alias Not Found",
                description=f"{MESSAGE_EMOJIS.failed} No alias named `{name}` exists.",
            )
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        self.bot.invalidate_aliases(ctx.guild.id)

        embed = request_embed(
            ctx=ctx,
            title="Alias Removed",
            description=f"{MESSAGE_EMOJIS.success} The alias `{name}` has been removed.",
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @alias.command(name="list")
    @require_permissions(author=["manage_guild"])
    @hybrid_cooldown(1, 10)
    async def list(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        aliases = await get_guild_aliases(self.bot, ctx.guild.id)

        if not aliases:
            embed = request_embed(
                ctx=ctx,
                title="No Aliases Configured",
                description=f"{MESSAGE_EMOJIS.failed} This server has no custom aliases.",
            )
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        lines = "\n".join(f"`{k}` → `{v}`" for k, v in aliases.items())
        if len(lines) > 4096:
            cutoff = lines.rfind("\n", 0, 4092)
            lines = lines[:cutoff if cutoff > 0 else 4092] + "\n..."
        embed = request_embed(
            ctx=ctx,
            title="Configured Aliases",
            description=lines,
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Alias(bot))
