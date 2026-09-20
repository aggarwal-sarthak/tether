from __future__ import annotations

import contextlib
import re
import time
from typing import Optional

import discord
from discord.ext import commands

from src.constants.colors import ERROR_COLOR, SUCCESS_COLOR
from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.base import base_embed
from src.core.embed.factory import request_embed
from src.core.storage.audit import record_audit
from src.core.storage.statusrole import disable_statusrole, get_statusrole_config, reset_statusrole
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.statusrole import SetupView

INVITE_REGEX = re.compile(r"(?:discord\.gg/|discord\.com/invite/)([A-Za-z0-9]+)")
MEMBER_DEBOUNCE_TTL = 10
INVITE_CACHE_TTL = 60


class StatusRole(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.cache: dict[int, dict] = {}
        self._presence_cache: dict[int, Optional[str]] = {}
        self._debounce: dict[int, float] = {}
        self._invite_cache: dict[int, tuple[set[str], float]] = {}

    async def get_config(self, guild_id: int) -> Optional[dict]:
        if guild_id in self.cache:
            return self.cache[guild_id]

        config = await get_statusrole_config(self.bot, guild_id)

        if config:
            self.cache[guild_id] = config

        return config

    async def update_cache(self, guild_id: int, config: Optional[dict]) -> None:
        if config is None:
            self.cache.pop(guild_id, None)
        else:
            self.cache[guild_id] = config

    def _invalidate_invite_cache(self, guild_id: int) -> None:
        self._invite_cache.pop(guild_id, None)

    async def get_guild_invites(self, guild: discord.Guild) -> set[str]:
        cached = self._invite_cache.get(guild.id)
        if cached:
            codes, fetched_at = cached
            if time.monotonic() - fetched_at < INVITE_CACHE_TTL:
                return codes

        try:
            invites = await guild.invites()
        except discord.Forbidden:
            return set()

        codes = {invite.code for invite in invites}

        if guild.vanity_url_code:
            codes.add(guild.vanity_url_code)

        self._invite_cache[guild.id] = (codes, time.monotonic())
        return codes

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite) -> None:
        if invite.guild:
            self._invalidate_invite_cache(invite.guild.id)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite) -> None:
        if invite.guild:
            self._invalidate_invite_cache(invite.guild.id)

    def extract_status(self, member: discord.Member) -> Optional[str]:
        for activity in member.activities:
            if isinstance(activity, discord.CustomActivity):
                return activity.name
        return None

    async def status_matches(
        self,
        guild: discord.Guild,
        status: str,
        condition: dict,
    ) -> bool:
        if condition["type"] == "text":
            needle = condition.get("value") or ""
            return needle.lower() in status.lower()

        matches = INVITE_REGEX.findall(status)
        if not matches:
            return False
        valid_codes = await self.get_guild_invites(guild)
        return any(code in valid_codes for code in matches)

    async def send_log(
        self,
        guild: discord.Guild,
        config: dict,
        member: discord.Member,
        action: str,
        status: Optional[str],
        matched: Optional[str],
    ) -> None:
        log_channel_id = config.get("log_channel_id")
        if not log_channel_id:
            return

        channel = guild.get_channel(log_channel_id)
        if not channel or not isinstance(channel, discord.TextChannel):
            return

        color = SUCCESS_COLOR if action == "added" else ERROR_COLOR
        role = guild.get_role(config["role_id"])

        embed = base_embed(
            title=f"Status Role {'Added' if action == 'added' else 'Removed'}",
            color=color,
        )
        embed.set_author(name=str(member), icon_url=member.display_avatar.url)
        embed.add_field(name="Member", value=member.mention, inline=True)
        embed.add_field(name="Role", value=role.mention if role else "Unknown", inline=True)
        embed.add_field(
            name="Current Status",
            value=f"`{status}`" if status else "*None*",
            inline=False,
        )
        if matched:
            embed.add_field(name="Matched", value=f"`{matched}`", inline=False)
        embed.set_footer(text=f"Member ID: {member.id}")

        with contextlib.suppress(discord.Forbidden):
            await channel.send(embed=embed)

    @commands.hybrid_group(name="statusrole", invoke_without_command=True)
    async def statusrole(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Status Role",
            description=(
                "`statusrole setup` - interactive setup wizard\n"
                "`statusrole disable` - disable the feature\n"
                "`statusrole reset` - delete the current config\n"
                "`statusrole status` - view current config\n"
                "`statusrole test <member>` - test a member's status"
            ),
        )
        await send_msg(ctx, embed=embed, reply=True)

    @statusrole.command(name="setup")
    @require_permissions(author=["administrator"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def setup(self, ctx: commands.Context) -> None:
        if ctx.guild is None:
            return

        view = SetupView(cog=self, ctx=ctx)
        embed = request_embed(
            ctx=ctx,
            title="Step 1 / 3 - Role",
            description=(
                "Select the role to assign from the dropdown below.\n\n"
                "If your role isn't listed, **type its ID or mention** in this channel instead."
            ),
        )

        if ctx.interaction:
            await ctx.interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            view.message = await ctx.interaction.original_response()
        else:
            view.message = await send_msg(ctx, embed=embed, view=view, reply=True)

        self.bot.loop.create_task(view.wait_for_role_message())

    @statusrole.command(name="disable")
    @require_permissions(author=["administrator"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def disable(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        await disable_statusrole(self.bot, ctx.guild.id)
        await record_audit(
            self.bot,
            ctx.guild.id,
            setting="statusrole",
            action="paused",
            detail="the status role",
            actor_id=ctx.author.id,
            actor_name=ctx.author.name,
            source="discord",
        )
        await self.update_cache(ctx.guild.id, None)

        embed = request_embed(ctx=ctx, title="Status Role Disabled")
        embed.description = f"{MESSAGE_EMOJIS.success} Status role has been disabled."
        await send_msg(ctx, embed=embed, reply=True)

    @statusrole.command(name="reset")
    @require_permissions(author=["administrator"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def reset(self, ctx: commands.Context) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        await reset_statusrole(self.bot, ctx.guild.id)
        await record_audit(
            self.bot,
            ctx.guild.id,
            setting="statusrole",
            action="reset",
            detail="the status role",
            actor_id=ctx.author.id,
            actor_name=ctx.author.name,
            source="discord",
        )
        await self.update_cache(ctx.guild.id, None)

        embed = request_embed(ctx=ctx, title="Status Role Reset")
        embed.description = f"{MESSAGE_EMOJIS.success} Config has been deleted. Run `statusrole setup` to configure it again."
        await send_msg(ctx, embed=embed, reply=True)

    @statusrole.command(name="status")
    @require_permissions(author=["administrator"])
    async def status(self, ctx: commands.Context) -> None:
        if ctx.guild is None:
            return

        config = await self.get_config(ctx.guild.id)

        if not config or not config.get("enabled"):
            embed = request_embed(
                ctx=ctx,
                title="Status Role",
                description=f"{MESSAGE_EMOJIS.failed} Currently disabled.",
            )
            await send_msg(ctx, embed=embed, reply=True)
            return

        role = ctx.guild.get_role(config["role_id"])
        log_ch = ctx.guild.get_channel(config["log_channel_id"]) if config.get("log_channel_id") else None
        condition = config.get("condition", {})
        condition_display = f"`{condition.get('value')}`" if condition.get("type") == "text" else "Valid server invite link"

        embed = request_embed(ctx=ctx, title="Status Role - Current Config")
        embed.add_field(name="Role", value=role.mention if role else "Unknown", inline=True)
        embed.add_field(name="Condition", value=condition_display, inline=True)
        embed.add_field(
            name="Log Channel",
            value=log_ch.mention if log_ch else "None",
            inline=True,
        )
        await send_msg(ctx, embed=embed, reply=True)

    @statusrole.command(name="test")
    @require_permissions(author=["administrator"])
    async def test(self, ctx: commands.Context, member: discord.Member) -> None:
        if ctx.guild is None:
            return

        config = await self.get_config(ctx.guild.id)

        if not config or not config.get("enabled"):
            embed = request_embed(
                ctx=ctx,
                title="Status Role",
                description=f"{MESSAGE_EMOJIS.failed} Feature is currently disabled.",
            )
            await send_msg(ctx, embed=embed, reply=True)
            return

        status = self.extract_status(member)
        condition = config.get("condition", {})

        qualifies = False
        if status:
            qualifies = await self.status_matches(ctx.guild, status, condition)

        role = ctx.guild.get_role(config["role_id"])
        has_role = role in member.roles if role else False

        embed = request_embed(ctx=ctx, title=f"Status Role Test - {member.display_name}")
        embed.add_field(
            name="Current Status",
            value=f"`{status}`" if status else "*No custom status*",
            inline=False,
        )
        embed.add_field(name="Qualifies", value="Yes" if qualifies else "No", inline=True)
        embed.add_field(name="Has Role", value="Yes" if has_role else "No", inline=True)

        await send_msg(ctx, embed=embed, reply=True)

    @commands.Cog.listener()
    async def on_presence_update(
        self,
        before: discord.Member,
        after: discord.Member,
    ) -> None:
        if after.guild is None or after.bot:
            return

        config = await self.get_config(after.guild.id)
        if not config or not config.get("enabled"):
            return

        role = after.guild.get_role(config["role_id"])
        if role is None:
            return

        current_status = self.extract_status(after)
        previous_status = self._presence_cache.get(after.id)

        if current_status == previous_status:
            return
        self._presence_cache[after.id] = current_status

        now = time.monotonic()
        if now - self._debounce.get(after.id, 0.0) < MEMBER_DEBOUNCE_TTL:
            return
        self._debounce[after.id] = now

        condition = config.get("condition", {})
        has_valid = bool(current_status and await self.status_matches(after.guild, current_status, condition))
        has_role = role in after.roles

        try:
            if has_valid and not has_role:
                await after.add_roles(role)
                await self.send_log(
                    guild=after.guild,
                    config=config,
                    member=after,
                    action="added",
                    status=current_status,
                    matched=condition.get("value") or "invite link",
                )
            elif not has_valid and has_role:
                await after.remove_roles(role)
                await self.send_log(
                    guild=after.guild,
                    config=config,
                    member=after,
                    action="removed",
                    status=current_status,
                    matched=None,
                )
        except discord.Forbidden:
            pass


