from __future__ import annotations

import asyncio
import contextlib
import re
import time
from typing import Optional

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

INVITE_REGEX = re.compile(r"(?:discord\.gg/|discord\.com/invite/)([A-Za-z0-9]+)")
MEMBER_DEBOUNCE_TTL = 10
INVITE_CACHE_TTL = 60


def _role_from_text(guild: discord.Guild, content: str) -> Optional[discord.Role]:
    content = content.strip()
    match = re.fullmatch(r"<@&(\d+)>|(\d+)", content)
    if not match:
        return None
    role_id = int(match.group(1) or match.group(2))
    return guild.get_role(role_id)


def _channel_from_text(guild: discord.Guild, content: str) -> Optional[discord.TextChannel]:
    content = content.strip()
    match = re.fullmatch(r"<#(\d+)>|(\d+)", content)
    if not match:
        return None
    ch_id = int(match.group(1) or match.group(2))
    ch = guild.get_channel(ch_id)
    return ch if isinstance(ch, discord.TextChannel) else None


class RoleSelect(discord.ui.Select):
    def __init__(self, roles: list[discord.Role]) -> None:
        options = [discord.SelectOption(label=role.name, value=str(role.id)) for role in roles[:25]]
        super().__init__(
            placeholder="Select the role to assign...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        self.view.selected_role_id = int(self.values[0])
        self.view.role_picked.set()

        role = interaction.guild.get_role(self.view.selected_role_id)
        embed = request_embed(
            ctx=self.view.ctx,
            title="Step 2 / 3 - Condition",
            description=f"Role set to {role.mention}.\n\nHow should the bot validate a member's status?",
        )
        await interaction.response.edit_message(embed=embed, view=_ConditionPickerView(self.view))


class _ConditionPickerView(discord.ui.View):
    def __init__(self, setup_view: SetupView) -> None:
        super().__init__(timeout=120)
        self._setup_view = setup_view

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self._setup_view.ctx.author.id:
            await interaction.response.send_message("This setup is not for you.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Custom Text", style=discord.ButtonStyle.primary, emoji="✏️")
    async def custom_text(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_modal(ConditionModal(self._setup_view))

    @discord.ui.button(label="Invite Link", style=discord.ButtonStyle.secondary, emoji="🔗")
    async def invite_link(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self._setup_view.condition_text = None
        await self._setup_view._advance_to_step3(interaction)


class ChannelSelect(discord.ui.ChannelSelect):
    def __init__(self) -> None:
        super().__init__(
            placeholder="Select a log channel (optional)...",
            min_values=0,
            max_values=1,
            channel_types=[discord.ChannelType.text],
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        self.view.selected_channel_id = self.values[0].id if self.values else None
        self.view.channel_picked.set()
        await self.view.finish(interaction)


class ConditionModal(discord.ui.Modal, title="Status Condition"):
    custom_text: discord.ui.TextInput = discord.ui.TextInput(
        label="Custom text to match (optional)",
        placeholder="e.g. discord.gg/myguild - leave blank to use server invites",
        required=False,
        max_length=200,
    )

    def __init__(self, view: SetupView) -> None:
        super().__init__()
        self.view = view

    async def on_submit(self, interaction: discord.Interaction) -> None:
        self.view.condition_text = self.custom_text.value.strip() or None
        self.view.view_message = await interaction.original_response()
        await self.view._advance_to_step3(interaction)


class SetupView(discord.ui.View):
    def __init__(self, cog: StatusRole, ctx: commands.Context) -> None:
        super().__init__(timeout=120)
        self.cog = cog
        self.ctx = ctx

        self.selected_role_id: Optional[int] = None
        self.selected_channel_id: Optional[int] = None
        self.condition_text: Optional[str] = None

        self.role_picked: asyncio.Event = asyncio.Event()
        self.channel_picked: asyncio.Event = asyncio.Event()

        self.view_message: Optional[discord.Message] = None

        assignable = [r for r in reversed(ctx.guild.roles) if not r.is_default() and r < ctx.guild.me.top_role]
        self.add_item(RoleSelect(assignable))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message("This setup is not for you.", ephemeral=True)
            return False
        return True

    async def _wait_for_role_message(self) -> None:
        def check(m: discord.Message) -> bool:
            return m.author.id == self.ctx.author.id and m.channel.id == self.ctx.channel.id and not self.role_picked.is_set()

        try:
            while not self.role_picked.is_set():
                msg: discord.Message = await self.cog.bot.wait_for("message", check=check, timeout=120)

                if self.role_picked.is_set():
                    return

                role = _role_from_text(self.ctx.guild, msg.content)

                if role is None or role.is_default() or role >= self.ctx.guild.me.top_role:
                    await msg.reply(
                        embed=request_embed(
                            ctx=self.ctx,
                            title="Invalid Role",
                            description="Couldn't find that role, or it's above my highest role.\nSend a valid role ID or mention and try again.",
                        ),
                        delete_after=6,
                    )
                    with contextlib.suppress(discord.Forbidden):
                        await msg.delete()
                    continue

                self.role_picked.set()
                self.selected_role_id = role.id

                with contextlib.suppress(discord.Forbidden):
                    await msg.delete()

                picker_embed = request_embed(
                    ctx=self.ctx,
                    title="Step 2 / 3 - Condition",
                    description=f"Role set to {role.mention}.\n\nHow should the bot validate a member's status?",
                )
                if self.view_message:
                    await self.view_message.edit(embed=picker_embed, view=_ConditionPickerView(self))
                return

        except asyncio.TimeoutError:
            pass

    async def _advance_to_step3(self, interaction: discord.Interaction) -> None:
        self.clear_items()
        self.add_item(ChannelSelect())

        embed = request_embed(
            ctx=self.ctx,
            title="Step 3 / 3 - Log Channel",
            description=(
                "Pick a log channel from the dropdown below.\n"
                "Role add/remove events will be posted there.\n\n"
                "If your channel isn't listed, **type its ID or mention** in this channel instead."
            ),
        )

        await interaction.response.defer()
        self.channel_picked.clear()
        if self.view_message:
            await self.view_message.edit(embed=embed, view=self)
        self.cog.bot.loop.create_task(self._wait_for_channel_message())

    async def _wait_for_channel_message(self) -> None:
        def check(m: discord.Message) -> bool:
            return m.author.id == self.ctx.author.id and m.channel.id == self.ctx.channel.id and not self.channel_picked.is_set()

        try:
            while not self.channel_picked.is_set():
                msg: discord.Message = await self.cog.bot.wait_for("message", check=check, timeout=120)

                if self.channel_picked.is_set():
                    return

                channel = _channel_from_text(self.ctx.guild, msg.content)

                if channel is None:
                    await msg.reply(
                        embed=request_embed(
                            ctx=self.ctx,
                            title="Invalid Channel",
                            description="Couldn't find that text channel.\nSend a valid channel ID or mention and try again.",
                        ),
                        delete_after=6,
                    )
                    with contextlib.suppress(discord.Forbidden):
                        await msg.delete()
                    continue

                self.channel_picked.set()
                self.selected_channel_id = channel.id

                with contextlib.suppress(discord.Forbidden):
                    await msg.delete()

                await self._persist_and_close()
                return

        except asyncio.TimeoutError:
            pass

    def _build_config(self) -> dict:
        return {
            "enabled": True,
            "role_id": self.selected_role_id,
            "log_channel_id": self.selected_channel_id,
            "condition": {
                "type": "text" if self.condition_text else "invite",
                "value": self.condition_text,
            },
        }

    async def _save_config(self, config: dict) -> None:
        guilds = self.cog.bot.mongo.collection("guilds")
        await guilds.update_one(
            {"_id": self.ctx.guild.id},
            {"$set": {"statusrole": config}},
            upsert=True,
        )
        await self.cog.update_cache(self.ctx.guild.id, config)

    def _success_embed(self, config: dict) -> discord.Embed:
        role = self.ctx.guild.get_role(config["role_id"])
        log_ch = self.ctx.guild.get_channel(config["log_channel_id"]) if config.get("log_channel_id") else None
        condition_display = f"`{self.condition_text}`" if self.condition_text else "Valid server invite link"
        embed = request_embed(ctx=self.ctx, title="Status Role Configured")
        embed.add_field(name="Role", value=role.mention if role else "Unknown", inline=True)
        embed.add_field(name="Condition", value=condition_display, inline=True)
        embed.add_field(
            name="Log Channel",
            value=log_ch.mention if log_ch else "None",
            inline=True,
        )
        return embed

    async def _persist_and_close(self) -> None:
        config = self._build_config()
        await self._save_config(config)
        self.stop()
        if self.view_message:
            await self.view_message.edit(embed=self._success_embed(config), view=None)

    async def finish(self, interaction: discord.Interaction) -> None:
        config = self._build_config()
        await self._save_config(config)
        self.stop()
        await interaction.response.edit_message(embed=self._success_embed(config), view=None)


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

        guilds = self.bot.mongo.collection("guilds")
        doc = await guilds.find_one({"_id": guild_id}, {"statusrole": 1})
        config = doc.get("statusrole") if doc else None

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

        color = discord.Color.green() if action == "added" else discord.Color.red()
        role = guild.get_role(config["role_id"])

        embed = discord.Embed(
            title=f"Status Role {'Added' if action == 'added' else 'Removed'}",
            color=color,
            timestamp=discord.utils.utcnow(),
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
            view.view_message = await ctx.interaction.original_response()
        else:
            view.view_message = await send_msg(ctx, embed=embed, view=view, reply=True)

        self.bot.loop.create_task(view._wait_for_role_message())

    @statusrole.command(name="disable")
    @require_permissions(author=["administrator"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def disable(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        guilds = self.bot.mongo.collection("guilds")
        await guilds.update_one(
            {"_id": ctx.guild.id},
            {"$set": {"statusrole.enabled": False}},
        )
        await self.update_cache(ctx.guild.id, None)

        embed = request_embed(ctx=ctx, title="Status Role Disabled")
        embed.description = f"{MESSAGE_EMOJIS.success} Status role has been disabled."
        await send_msg(ctx, embed=embed, reply=True)

    @statusrole.command(name="reset")
    @require_permissions(author=["administrator"], bot=["manage_roles"])
    @hybrid_cooldown(1, 10)
    async def reset(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        guilds = self.bot.mongo.collection("guilds")
        await guilds.update_one(
            {"_id": ctx.guild.id},
            {"$unset": {"statusrole": ""}},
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
        embed.add_field(name="Qualifies", value="✅ Yes" if qualifies else "❌ No", inline=True)
        embed.add_field(name="Has Role", value="✅ Yes" if has_role else "❌ No", inline=True)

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


# async def setup(bot: commands.Bot) -> None:
#     await bot.add_cog(StatusRole(bot))
