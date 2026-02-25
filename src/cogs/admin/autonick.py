from __future__ import annotations

import asyncio

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.autonick import (
    get_autonick_configs,
    remove_autonick_config,
    toggle_autonick_config,
)
from src.core.utils.send import send_msg
from src.core.views.autonick import AutoNickBuilder


class AutoNick(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _can_edit_member(self, member: discord.Member) -> bool:
        guild = member.guild
        me = guild.me

        if me is None:
            return False

        if member == guild.owner:
            return False

        return not member.top_role >= me.top_role

    async def _apply_nickname(
        self,
        member: discord.Member,
        prefix: str | None,
        suffix: str | None,
    ) -> bool:
        if not self._can_edit_member(member):
            return False

        prefix = prefix or ""
        suffix = suffix or ""

        if prefix and not prefix.endswith(" "):
            prefix = f"{prefix} "

        if suffix and not suffix.startswith(" "):
            suffix = f" {suffix}"

        if len(prefix) + len(suffix) >= 32:
            return False

        available = 32 - len(prefix) - len(suffix)
        base = member.name[:available]
        expected = f"{prefix}{base}{suffix}"

        if member.nick == expected:
            return False

        try:
            await member.edit(nick=expected)
            await asyncio.sleep(0.3)
            return True
        except (discord.Forbidden, discord.HTTPException):
            return False

    async def _process_member(
        self,
        member: discord.Member,
        trigger: str,
        role_ids: set[int] | None = None,
    ) -> None:
        configs = await get_autonick_configs(
            self.bot,
            member.guild.id,
        )

        matches = []

        for config in configs:
            if not config["enabled"]:
                continue

            if config["trigger"] != trigger:
                continue

            if config["target"] == "bot" and not member.bot:
                continue

            if config["target"] == "user" and member.bot:
                continue

            if trigger in ("role_add", "role_remove") and (not role_ids or config["role_id"] not in role_ids):
                continue

            matches.append(config)

        if not matches:
            return

        rule = sorted(matches, key=lambda x: x["priority"])[0]

        await self._apply_nickname(
            member,
            rule.get("prefix"),
            rule.get("suffix"),
        )

    @commands.hybrid_group(
        name="autonick",
        invoke_without_command=True,
        description="Manage autonick rules that automatically change member nicknames based on triggers",
        ignore_extra=False,
    )
    @require_permissions(author=["administrator"])
    async def autonick(self, ctx: commands.Context) -> None:
        embed = request_embed(ctx=ctx, title="Autonick Configuration")
        embed.add_field(name="Create Rule", value="`autonick create`", inline=False)
        embed.add_field(name="List Rules", value="`autonick list`", inline=False)
        embed.add_field(name="Remove Rule", value="`autonick remove <id>`", inline=False)
        embed.add_field(name="Toggle Rule", value="`autonick toggle <id>`", inline=False)
        embed.add_field(name="Apply Rule", value="`autonick apply <id>`", inline=False)

        await send_msg(ctx, embed=embed)

    @autonick.command(name="create", aliases=["add", "new"])
    async def create(self, ctx: commands.Context) -> None:
        if ctx.guild is None:
            return

        guild = ctx.guild
        me = guild.me

        if me is None:
            return

        author = ctx.author

        valid_roles = [r for r in guild.roles if not r.is_default() and r < me.top_role and r < author.top_role]

        valid_roles = sorted(valid_roles, reverse=True)[:25]

        view = AutoNickBuilder(ctx)

        view.select_role.options = [discord.SelectOption(label=r.name, value=str(r.id)) for r in valid_roles]

        embed = view.build_embed()

        await send_msg(ctx, embed=embed, view=view)

    @autonick.command(name="list", aliases=["show", "rules"])
    async def list(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        configs = await get_autonick_configs(self.bot, ctx.guild.id)

        embed = request_embed(ctx=ctx, title="Autonick Rules")

        if not configs:
            embed.description = "No autonick rules configured."
            await send_msg(ctx, embed=embed)
            return

        sorted_configs = sorted(
            configs,
            key=lambda x: (x["priority"], x["id"]),
        )

        for index, config in enumerate(sorted_configs, start=1):
            status = MESSAGE_EMOJIS.success if config["enabled"] else MESSAGE_EMOJIS.failed

            trigger_map = {
                "join": "Member Join",
                "role_add": "Role Added",
                "role_remove": "Role Removed",
            }

            trigger_label = trigger_map.get(config["trigger"], config["trigger"])

            role_display = "None"

            if config["role_id"]:
                role = ctx.guild.get_role(config["role_id"])
                role_display = role.mention if role else "Deleted Role"

            prefix = config.get("prefix") or ""
            suffix = config.get("suffix") or ""
            preview = f"{prefix}User{suffix}"

            embed.add_field(
                name=f"{index}. Rule `{config['id']}`",
                value=(
                    f"**Status:** {status}\n"
                    f"**Target:** {config['target'].capitalize()}\n"
                    f"**Trigger:** {trigger_label}\n"
                    f"**Role:** {role_display}\n"
                    f"**Preview:** `{preview}`"
                ),
                inline=False,
            )

        await send_msg(ctx, embed=embed)

    @autonick.command(name="remove", aliases=["delete", "del"])
    async def remove(self, ctx: commands.Context, rule_id: str) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        removed = await remove_autonick_config(
            self.bot,
            ctx.guild.id,
            rule_id,
        )

        embed = request_embed(ctx=ctx, title="Autonick Remove")

        if not removed:
            embed.description = f"{MESSAGE_EMOJIS.failed} Rule not found."
        else:
            embed.description = f"{MESSAGE_EMOJIS.success} Rule removed."

        await send_msg(ctx, embed=embed)

    @autonick.command(name="toggle")
    @require_permissions(author=["administrator"])
    async def toggle(self, ctx: commands.Context, rule_id: str) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        success = await toggle_autonick_config(
            self.bot,
            ctx.guild.id,
            rule_id,
        )

        embed = request_embed(ctx=ctx, title="Autonick Toggle")

        if not success:
            embed.description = f"{MESSAGE_EMOJIS.failed} Rule not found."
        else:
            embed.description = f"{MESSAGE_EMOJIS.success} Rule `{rule_id}` toggled."

        await send_msg(ctx, embed=embed)

    @autonick.command(name="apply", aliases=["execute", "run"])
    @require_permissions(author=["administrator"])
    async def apply(self, ctx: commands.Context, rule_id: str) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        configs = await get_autonick_configs(self.bot, ctx.guild.id)
        rule = next((c for c in configs if c["id"] == rule_id), None)

        embed = request_embed(ctx=ctx, title="Autonick Apply")

        if not rule:
            embed.description = f"{MESSAGE_EMOJIS.failed} Rule not found."
            await send_msg(ctx, embed=embed)
            return

        if not rule["enabled"]:
            embed.description = f"{MESSAGE_EMOJIS.failed} Rule is disabled."
            await send_msg(ctx, embed=embed)
            return

        applied = 0
        skipped = 0

        for member in ctx.guild.members:
            if rule["target"] == "bot" and not member.bot:
                continue

            if rule["target"] == "user" and member.bot:
                continue

            if rule["trigger"] in ("role_add", "role_remove") and (rule["role_id"] not in {r.id for r in member.roles}):
                continue

            success = await self._apply_nickname(
                member,
                rule.get("prefix"),
                rule.get("suffix"),
            )

            if success:
                applied += 1
            else:
                skipped += 1

        embed.add_field(name="Applied", value=str(applied))
        embed.add_field(name="Skipped", value=str(skipped))

        await send_msg(ctx, embed=embed)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        await self._process_member(member, "join")

    @commands.Cog.listener()
    async def on_member_update(
        self,
        before: discord.Member,
        after: discord.Member,
    ) -> None:
        if before.roles == after.roles:
            return

        added = {r.id for r in after.roles} - {r.id for r in before.roles}
        removed = {r.id for r in before.roles} - {r.id for r in after.roles}

        if added:
            await self._process_member(after, "role_add", added)

        if removed:
            await self._process_member(after, "role_remove", removed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AutoNick(bot))
