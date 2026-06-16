from __future__ import annotations

import asyncio
from typing import Literal

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import defer_interaction, send_msg


class Role(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="role",
        invoke_without_command=True,
        ignore_extra=False,
    )
    async def role(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Role Commands",
        )
        embed.add_field(name="Add Role", value="`role add <roles> <members>`", inline=False)
        embed.add_field(name="Remove Role", value="`role remove <roles> <members>`", inline=False)
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @role.command(name="add")
    @require_permissions(author=["manage_roles"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def role_add(
        self,
        ctx: commands.Context,
        *,
        args: str,
    ) -> None:
        await defer_interaction(ctx)

        await self._handle(ctx, args, mode="add")

    @role.command(name="remove")
    @require_permissions(author=["manage_roles"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def role_remove(
        self,
        ctx: commands.Context,
        *,
        args: str,
    ) -> None:
        await defer_interaction(ctx)

        await self._handle(ctx, args, mode="remove")

    async def _handle(
        self,
        ctx: commands.Context,
        args: str,
        *,
        mode: Literal["add", "remove"],
    ) -> None:
        if ctx.guild is None:
            return

        guild = ctx.guild
        bot_member = guild.me
        tokens = args.split()

        if bot_member is None:
            return

        roles = self._resolve_roles(ctx, tokens)

        if not roles:
            embed = request_embed(ctx=ctx, title="No Roles Found", description=f"{MESSAGE_EMOJIS.failed} No valid roles were provided.")
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        for role in roles:
            if role >= bot_member.top_role:
                embed = request_embed(ctx=ctx, title="Hierarchy Error", description=f"{MESSAGE_EMOJIS.failed} I cannot manage {role.mention} as it is above my highest role.")
                await send_msg(ctx, embed=embed, ephemeral=True)
                return
            if ctx.author.id != guild.owner_id and role >= ctx.author.top_role:
                embed = request_embed(ctx=ctx, title="Hierarchy Error", description=f"{MESSAGE_EMOJIS.failed} You cannot manage {role.mention} as it is above your highest role.")
                await send_msg(ctx, embed=embed, ephemeral=True)
                return

        members = await self._resolve_members(ctx, tokens)

        if not members:
            embed = request_embed(ctx=ctx, title="No Members Found", description=f"{MESSAGE_EMOJIS.failed} No valid members were provided.")
            await send_msg(ctx, embed=embed, ephemeral=True)
            return

        targets: list[tuple[discord.Member, discord.Role]] = []

        for member in members:
            for role in roles:
                if (mode == "add" and role not in member.roles) or (mode == "remove" and role in member.roles):
                    targets.append((member, role))

        if not targets:
            embed = request_embed(ctx=ctx, title="No Changes Needed", description=f"{MESSAGE_EMOJIS.warning} All specified members already have the correct roles.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        async def apply(pair: tuple[discord.Member, discord.Role]) -> bool:
            member, role = pair
            try:
                if mode == "add":
                    await member.add_roles(
                        role,
                        reason=f"By {ctx.author} ({ctx.author.id})",
                    )
                else:
                    await member.remove_roles(
                        role,
                        reason=f"By {ctx.author} ({ctx.author.id})",
                    )
                return True
            except (discord.Forbidden, discord.HTTPException):
                return False

        results = await asyncio.gather(
            *(apply(pair) for pair in targets),
            return_exceptions=True,
        )

        success = sum(1 for r in results if r is True)
        failed = sum(1 for r in results if r is not True)
        skipped = len(members) * len(roles) - len(targets)

        embed = request_embed(
            ctx=ctx,
            title="Role Update",
        )
        embed.add_field(
            name="Roles",
            value=", ".join(r.mention for r in roles),
            inline=False,
        )
        embed.add_field(
            name="Action",
            value=mode.capitalize(),
            inline=True,
        )
        embed.add_field(
            name="Changed",
            value=str(success),
            inline=True,
        )
        embed.add_field(
            name="Skipped",
            value=str(skipped),
            inline=True,
        )
        embed.add_field(
            name="Failed",
            value=str(failed),
            inline=True,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )

    def _resolve_roles(
        self,
        ctx: commands.Context,
        tokens: list[str],
    ) -> list[discord.Role]:
        guild = ctx.guild
        roles: dict[int, discord.Role] = {}

        for role in ctx.message.role_mentions:
            roles[role.id] = role

        for token in tokens:
            if token.isdigit():
                role = guild.get_role(int(token))
                if role:
                    roles[role.id] = role

        return list(roles.values())

    async def _resolve_members(
        self,
        ctx: commands.Context,
        tokens: list[str],
    ) -> list[discord.Member]:
        guild = ctx.guild

        flag_aliases = {
            "--all": {"--all", "-a", "all", "everyone"},
            "--bots": {"--bots", "--bot", "-b", "bots", "bot"},
            "--humans": {"--humans", "--human", "-h", "humans", "human"},
        }

        flags: set[str] = set()

        for token in tokens:
            for canonical, aliases in flag_aliases.items():
                if token.lower() in aliases:
                    flags.add(canonical)

        flag_count = sum(f in flags for f in ("--all", "--bots", "--humans"))
        if flag_count > 1:
            return []

        if flags:
            if not ctx.bot.intents.members:
                return []
            if not guild.chunked:
                await guild.chunk()

        if "--all" in flags:
            return guild.members

        if "--bots" in flags:
            return [m for m in guild.members if m.bot]

        if "--humans" in flags:
            return [m for m in guild.members if not m.bot]

        members: dict[int, discord.Member] = {}

        for token in tokens:
            if token.isdigit():
                mid = int(token)
                member = guild.get_member(mid)
                if member is None:
                    try:
                        member = await guild.fetch_member(mid)
                    except (discord.NotFound, discord.Forbidden):
                        continue
                members[member.id] = member

        for member in ctx.message.mentions:
            members[member.id] = member

        return list(members.values())


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Role(bot))
