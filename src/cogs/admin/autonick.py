from __future__ import annotations

import asyncio
import random
import unicodedata

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.audit import record_audit
from src.core.storage.autonick import (
    get_autonick_configs,
    remove_autonick_config,
    toggle_autonick_config,
)
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.autonick import AutoNickBuilder
from src.core.views.confirmation import ConfirmationView


class AutoNick(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _can_manage_member(
        self,
        actor: discord.Member,
        target: discord.Member,
    ) -> bool:
        guild = target.guild
        me = guild.me

        if me is None:
            return False

        if target.id == guild.owner_id:
            return False

        if target.id == actor.id:
            return False

        if actor.id != guild.owner_id and target.top_role >= actor.top_role:
            return False

        return target.top_role < me.top_role

    async def _apply_nickname(
        self,
        member: discord.Member,
        prefix: str | None,
        suffix: str | None,
    ) -> bool:
        guild = member.guild
        me = guild.me

        if me is None:
            return False

        if member.top_role >= me.top_role:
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

            if trigger in ("role_add", "role_remove") and (
                not role_ids or config["role_id"] not in role_ids
            ):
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

    async def _send_unique_nick_error(
        self,
        ctx: commands.Context,
        description: str,
    ) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Unique Nicknames",
            description=description,
        )

        await send_msg(ctx, embed=embed)

    @staticmethod
    def _parse_unique_names(
        raw: str,
    ) -> tuple[list[str], int]:

        parsed_names: list[str] = []
        seen_names: set[str] = set()

        invalid_names = 0

        for line in raw.splitlines():
            normalized = unicodedata.normalize(
                "NFKC",
                line.strip(),
            )

            if not normalized:
                continue

            if len(normalized) > 32:
                invalid_names += 1
                continue

            lowered = normalized.casefold()

            if lowered in seen_names:
                continue

            seen_names.add(lowered)

            parsed_names.append(normalized)

        return parsed_names, invalid_names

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
        embed.add_field(
            name="Remove Rule", value="`autonick remove <id>`", inline=False
        )
        embed.add_field(
            name="Toggle Rule", value="`autonick toggle <id>`", inline=False
        )
        embed.add_field(name="Apply Rule", value="`autonick apply <id>`", inline=False)
        embed.add_field(
            name="Unique Nicknames", value="`autonick unique`", inline=False
        )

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

        valid_roles = [
            r
            for r in guild.roles
            if not r.is_default() and r < me.top_role and r < author.top_role
        ]

        valid_roles = sorted(valid_roles, reverse=True)[:25]

        view = AutoNickBuilder(ctx)

        view.select_role.options = [
            discord.SelectOption(label=r.name, value=str(r.id)) for r in valid_roles
        ]

        embed = view.build_embed()

        await send_msg(ctx, embed=embed, view=view)

    @autonick.command(name="list", aliases=["show", "rules"])
    async def list(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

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
            status = (
                MESSAGE_EMOJIS.success if config["enabled"] else MESSAGE_EMOJIS.failed
            )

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
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        removed = await remove_autonick_config(
            self.bot,
            ctx.guild.id,
            rule_id,
        )

        if removed:
            await record_audit(
                self.bot,
                ctx.guild.id,
                setting="autonick",
                action="removed",
                detail="a nickname rule",
                actor_id=ctx.author.id,
                actor_name=ctx.author.name,
                source="discord",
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
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        success = await toggle_autonick_config(
            self.bot,
            ctx.guild.id,
            rule_id,
        )

        if success:
            await record_audit(
                self.bot,
                ctx.guild.id,
                setting="autonick",
                action="toggled",
                detail="a nickname rule",
                actor_id=ctx.author.id,
                actor_name=ctx.author.name,
                source="discord",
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
        await defer_interaction(ctx)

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

            if rule["trigger"] in ("role_add", "role_remove") and (
                rule["role_id"] not in {r.id for r in member.roles}
            ):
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

    @autonick.command(name="unique", aliases=["unq", "random"])
    @require_permissions(author=["administrator"])
    async def unique(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        # A slash command can be run in a channel the bot cannot view, but
        # Discord sends no message events for such a channel, so the wait_for
        # below could never fire: the command would sit for the full timeout and
        # only then fail. Say so immediately instead.
        if not ctx.channel.permissions_for(ctx.guild.me).read_messages:
            await self._send_unique_nick_error(
                ctx,
                f"{MESSAGE_EMOJIS.failed} I can't see messages in this channel, "
                "so I won't receive your upload. Give me View Channel here, or "
                "run this in a channel I can read.",
            )
            return

        prompt_embed = request_embed(
            ctx=ctx,
            title="Unique Nicknames",
            description=(
                "Upload a `.txt` file containing " "unique nicknames, one per line."
            ),
        )

        await send_msg(ctx, embed=prompt_embed)

        def message_check(message: discord.Message) -> bool:
            return (
                message.author == ctx.author
                and message.channel == ctx.channel
                and len(message.attachments) > 0
            )

        try:
            message = await self.bot.wait_for(
                "message",
                timeout=300,
                check=message_check,
            )

        except asyncio.TimeoutError:
            await self._send_unique_nick_error(
                ctx,
                f"{MESSAGE_EMOJIS.failed} Timed out waiting for file upload.",
            )
            return

        attachment = message.attachments[0]

        if (
            attachment.content_type
            and not attachment.content_type.startswith("text/plain")
        ) or not attachment.filename.lower().endswith(".txt"):
            await self._send_unique_nick_error(
                ctx,
                f"{MESSAGE_EMOJIS.failed} File must be a text file.",
            )

            return

        if attachment.size > 2_000_000:
            await self._send_unique_nick_error(
                ctx,
                f"{MESSAGE_EMOJIS.failed} File size exceeds 2 MB.",
            )

            return

        try:
            raw_content = await attachment.read()

            decoded_content = raw_content.decode("utf-8")

        except UnicodeDecodeError:
            await self._send_unique_nick_error(
                ctx,
                f"{MESSAGE_EMOJIS.failed} Failed to decode file as UTF-8.",
            )

            return

        parsed_names, invalid_names = self._parse_unique_names(
            decoded_content,
        )

        editable_members = [
            member
            for member in ctx.guild.members
            if self._can_manage_member(
                ctx.author,
                member,
            )
        ]

        if not editable_members:
            await self._send_unique_nick_error(
                ctx,
                f"{MESSAGE_EMOJIS.failed} No editable members found.",
            )

            return

        if len(parsed_names) < len(editable_members):
            await self._send_unique_nick_error(
                ctx,
                (
                    f"{MESSAGE_EMOJIS.failed} "
                    f"Not enough unique names provided.\n\n"
                    f"Unique Names: `{len(parsed_names)}`\n"
                    f"Editable Members: `{len(editable_members)}`"
                ),
            )

            return

        preview_embed = request_embed(
            ctx=ctx,
            title="Unique Nicknames Confirmation",
            description=(
                f"Loaded `{len(parsed_names)}` unique names.\n"
                f"Editable Members: `{len(editable_members)}`\n"
                f"Invalid Names Removed: `{invalid_names}`"
            ),
        )

        view = ConfirmationView(ctx.author.id)

        confirmation_message = await message.reply(
            embed=preview_embed,
            view=view,
        )

        view.message = confirmation_message

        await view.wait()

        if view.confirmed is None:
            timeout_embed = request_embed(
                ctx=ctx,
                title="Unique Nicknames",
                description=(f"{MESSAGE_EMOJIS.failed} " "Confirmation timed out."),
            )

            await confirmation_message.edit(
                embed=timeout_embed,
                view=None,
            )

            return

        if view.confirmed is False:
            cancel_embed = request_embed(
                ctx=ctx,
                title="Unique Nicknames",
                description=(f"{MESSAGE_EMOJIS.failed} " "Operation cancelled."),
            )

            await confirmation_message.edit(
                embed=cancel_embed,
                view=None,
            )

            return

        random.shuffle(parsed_names)
        random.shuffle(editable_members)

        progress_embed = request_embed(
            ctx=ctx,
            title="Unique Nicknames",
            description="Applying nicknames...",
        )

        await confirmation_message.edit(
            embed=progress_embed,
            view=None,
        )

        applied = 0
        skipped = 0

        failed_members: list[str] = []

        for index, (member, nickname) in enumerate(
            zip(editable_members, parsed_names),
            start=1,
        ):
            try:
                await member.edit(
                    nick=nickname,
                    reason=f"Unique nickname assignment by {ctx.author}",
                )

                applied += 1

            except (
                discord.Forbidden,
                discord.HTTPException,
            ) as exc:
                skipped += 1

                failed_members.append(
                    f"{member} -> {type(exc).__name__}",
                )

            if index % 100 == 0:
                progress_embed.description = (
                    f"Applying nicknames...\n\n"
                    f"Processed: `{index}` / "
                    f"`{len(editable_members)}`"
                )

                await confirmation_message.edit(
                    embed=progress_embed,
                )

        result_embed = request_embed(
            ctx=ctx,
            title="Unique Nicknames Applied",
            description=(
                f"{MESSAGE_EMOJIS.success} " "Unique nickname assignment completed."
            ),
        )

        result_embed.add_field(
            name="Applied",
            value=str(applied),
        )

        result_embed.add_field(
            name="Skipped",
            value=str(skipped),
        )

        result_embed.add_field(
            name="Unique Names",
            value=str(len(parsed_names)),
        )

        if invalid_names > 0:
            result_embed.add_field(
                name="Invalid Names Removed",
                value=str(invalid_names),
            )

        if failed_members:
            preview = "\n".join(
                failed_members[:10],
            )

            if len(failed_members) > 10:
                preview += "\n..."

            result_embed.add_field(
                name="Failed Members",
                value=f"```{preview}```",
                inline=False,
            )

        try:
            await confirmation_message.edit(
                embed=result_embed,
                view=None,
            )

        except discord.HTTPException:
            await send_msg(
                ctx,
                embed=result_embed,
            )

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
