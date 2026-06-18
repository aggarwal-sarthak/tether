from __future__ import annotations

import contextlib

import discord
from discord.ext import commands

from src.core.storage.logs import get_log_config


def _user(u: discord.User | discord.Member) -> str:
    return f"<@{u.id}> (`{u.id}`)"


def _ch(c: discord.abc.GuildChannel) -> str:
    return f"<#{c.id}> (`{c.id}`)"


def _role(r: discord.Role) -> str:
    return f"<@&{r.id}> (`{r.id}`)"


class ServerLogger(commands.Cog):
    """Dispatch configurable guild event logs to per-type channels."""

    def __init__(self, bot: commands.Bot) -> None:
        """Initialize cog."""
        self.bot = bot

    async def _get_channel(self, guild_id: int, log_type: str) -> discord.TextChannel | None:
        cfg = await get_log_config(self.bot, guild_id)
        channel_id = cfg.get(log_type)
        if not channel_id:
            return None
        channel = self.bot.get_channel(channel_id)
        if isinstance(channel, discord.TextChannel):
            return channel
        with contextlib.suppress(discord.NotFound, discord.Forbidden):
            fetched = await self.bot.fetch_channel(channel_id)
            if isinstance(fetched, discord.TextChannel):
                return fetched
        return None

    async def _send(self, channel: discord.TextChannel, content: str) -> None:
        with contextlib.suppress(discord.HTTPException, discord.Forbidden):
            await channel.send(content, allowed_mentions=discord.AllowedMentions.none())

    # ── message_delete ────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        """Log deleted messages."""
        if message.guild is None or message.author.bot:
            return
        ch = await self._get_channel(message.guild.id, "message_delete")
        if ch is None:
            return

        deleter: discord.User | discord.Member | None = None
        with contextlib.suppress(discord.HTTPException, discord.Forbidden):
            async for entry in message.guild.audit_logs(limit=5, action=discord.AuditLogAction.message_delete):
                if (
                    entry.target
                    and getattr(entry.target, "id", None) == message.author.id
                    and getattr(entry.extra, "channel", None) == message.channel
                ):
                    deleter = entry.user
                    break

        by = f" by {_user(deleter)}" if deleter and deleter.id != message.author.id else ""
        preview = f"\n```{message.content[:200]}```" if message.content else ""
        await self._send(ch, f"{_user(message.author)} message deleted{by} in {_ch(message.channel)}{preview}")

    # ── message_edit ──────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        """Log edited messages."""
        if before.guild is None or before.author.bot or before.content == after.content:
            return
        ch = await self._get_channel(before.guild.id, "message_edit")
        if ch is None:
            return

        b = before.content[:200]
        a = after.content[:200]
        await self._send(
            ch,
            f"{_user(before.author)} message edited in {_ch(before.channel)}\nBefore: ```{b}```After: ```{a}```",
        )

    # ── member_join ───────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        """Log member joins."""
        ch = await self._get_channel(member.guild.id, "member_join")
        if ch is None:
            return

        created = f"<t:{int(member.created_at.timestamp())}:R>"
        await self._send(ch, f"{_user(member)} joined the guild [created {created}]")

    # ── member_leave ──────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        """Log member leaves and kicks."""
        joined = f"<t:{int(member.joined_at.timestamp())}:R>" if member.joined_at else "unknown"

        banned = await self._audit_user(member.guild, discord.AuditLogAction.ban, member.id)
        if banned:
            return

        kicker = await self._audit_user(member.guild, discord.AuditLogAction.kick, member.id)
        if kicker:
            ch = await self._get_channel(member.guild.id, "member_kick")
            if ch:
                await self._send(ch, f"{_user(member)} was kicked by {_user(kicker)} [joined {joined}]")
            return

        ch = await self._get_channel(member.guild.id, "member_leave")
        if ch:
            await self._send(ch, f"{_user(member)} left the guild [joined {joined}]")

    # ── member_ban ────────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        """Log bans."""
        ch = await self._get_channel(guild.id, "member_ban")
        if ch is None:
            return

        mod = await self._audit_user(guild, discord.AuditLogAction.ban, user.id)
        by = f" by {_user(mod)}" if mod else ""
        await self._send(ch, f"{_user(user)} was banned{by}")

    # ── member_unban ──────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        """Log unbans."""
        ch = await self._get_channel(guild.id, "member_unban")
        if ch is None:
            return

        mod = await self._audit_user(guild, discord.AuditLogAction.unban, user.id)
        by = f" by {_user(mod)}" if mod else ""
        await self._send(ch, f"{_user(user)} was unbanned{by}")

    # ── role_create ───────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_guild_role_create(self, role: discord.Role) -> None:
        """Log role creation."""
        ch = await self._get_channel(role.guild.id, "role_create")
        if ch is None:
            return

        mod = await self._audit_user(role.guild, discord.AuditLogAction.role_create, role.id)
        by = f" by {_user(mod)}" if mod else ""
        await self._send(ch, f"{_role(role)} was created{by}")

    # ── role_delete ───────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: discord.Role) -> None:
        """Log role deletion."""
        ch = await self._get_channel(role.guild.id, "role_delete")
        if ch is None:
            return

        mod = await self._audit_user(role.guild, discord.AuditLogAction.role_delete, role.id)
        by = f" by {_user(mod)}" if mod else ""
        await self._send(ch, f"**@{role.name}** (`{role.id}`) was deleted{by}")

    # ── role_update ───────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_guild_role_update(self, before: discord.Role, after: discord.Role) -> None:
        """Log role updates."""
        ch = await self._get_channel(before.guild.id, "role_update")
        if ch is None:
            return

        mod = await self._audit_user(after.guild, discord.AuditLogAction.role_update, after.id)
        by = f" by {_user(mod)}" if mod else ""

        if before.name != after.name:
            await self._send(ch, f"{_role(after)} name changed{by}\n```Before: {before.name}\nAfter: {after.name}```")

        if before.color != after.color:
            await self._send(ch, f"{_role(after)} color changed{by} - `{before.color}` → `{after.color}`")

        if before.hoist != after.hoist:
            state = "is now hoisted" if after.hoist else "is no longer hoisted"
            await self._send(ch, f"{_role(after)} {state}{by}")

        if before.mentionable != after.mentionable:
            state = "is now mentionable" if after.mentionable else "is no longer mentionable"
            await self._send(ch, f"{_role(after)} {state}{by}")

        if before.permissions != after.permissions:
            before_set = set(before.permissions)
            after_set = set(after.permissions)
            added = [name.replace("_", " ").title() for name, val in after_set if val and (name, False) in before_set]
            removed = [name.replace("_", " ").title() for name, val in before_set if val and (name, False) in after_set]
            if added or removed:
                lines: list[str] = []
                if added:
                    lines.append(f"Added: {', '.join(added)}")
                if removed:
                    lines.append(f"Removed: {', '.join(removed)}")
                await self._send(ch, f"{_role(after)} permissions changed{by}\n```{chr(10).join(lines)}```")

    async def _audit_user(
        self,
        guild: discord.Guild,
        action: discord.AuditLogAction,
        target_id: int,
    ) -> discord.User | discord.Member | None:
        """Fetch the responsible user for a recent audit log entry matching target_id."""
        if not guild.me.guild_permissions.view_audit_log:
            return None
        with contextlib.suppress(discord.HTTPException, discord.Forbidden):
            async for entry in guild.audit_logs(limit=5, action=action):
                if entry.target and getattr(entry.target, "id", None) == target_id:
                    return entry.user
        return None

    # ── channel_create ────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel) -> None:
        """Log channel creation."""
        ch = await self._get_channel(channel.guild.id, "channel_create")
        if ch is None:
            return

        user = await self._audit_user(channel.guild, discord.AuditLogAction.channel_create, channel.id)
        by = f" by {_user(user)}" if user else ""
        await self._send(ch, f"{_ch(channel)} was created{by}")

    # ── channel_delete ────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        """Log channel deletion."""
        ch = await self._get_channel(channel.guild.id, "channel_delete")
        if ch is None:
            return

        user = await self._audit_user(channel.guild, discord.AuditLogAction.channel_delete, channel.id)
        by = f" by {_user(user)}" if user else ""
        await self._send(ch, f"**#{channel.name}** (`{channel.id}`) was deleted{by}")

    # ── channel_update ────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_guild_channel_update(
        self,
        before: discord.abc.GuildChannel,
        after: discord.abc.GuildChannel,
    ) -> None:
        """Log channel updates."""
        ch = await self._get_channel(before.guild.id, "channel_update")
        if ch is None:
            return

        parts: list[str] = []
        if before.name != after.name:
            parts.append(f"name #{before.name} → #{after.name}")
        if getattr(before, "topic", None) != getattr(after, "topic", None):
            parts.append("topic changed")
        if getattr(before, "slowmode_delay", None) != getattr(after, "slowmode_delay", None):
            parts.append(f"slowmode {getattr(before, 'slowmode_delay', 0)}s → {getattr(after, 'slowmode_delay', 0)}s")
        if getattr(before, "nsfw", None) != getattr(after, "nsfw", None):
            parts.append(f"nsfw → {getattr(after, 'nsfw', False)}")

        if not parts:
            return

        user = await self._audit_user(after.guild, discord.AuditLogAction.channel_update, after.id)
        by = f" by {_user(user)}" if user else ""
        await self._send(ch, f"{_ch(after)} updated{by} -{', '.join(parts)}")

    # ── nickname_change ───────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        """Log nickname, role, and timeout changes."""
        nick_changed = before.nick != after.nick
        roles_changed = before.roles != after.roles
        timeout_changed = before.timed_out_until != after.timed_out_until

        if timeout_changed:
            ch = await self._get_channel(before.guild.id, "member_timeout")
            if ch:
                mod = await self._audit_user(before.guild, discord.AuditLogAction.member_update, after.id)
                by = f" by {_user(mod)}" if mod and mod.id != after.id else ""
                if after.timed_out_until:
                    until = f"<t:{int(after.timed_out_until.timestamp())}:R>"
                    await self._send(ch, f"{_user(after)} timed out{by} until {until}")
                else:
                    await self._send(ch, f"{_user(after)} timeout removed{by}")

        if nick_changed:
            ch = await self._get_channel(before.guild.id, "nickname_change")
            if ch:
                mod = await self._audit_user(before.guild, discord.AuditLogAction.member_update, after.id)
                by = f" by {_user(mod)}" if mod and mod.id != after.id else ""
                b = before.nick or before.name
                a = after.nick or after.name
                await self._send(ch, f"{_user(after)} nickname changed{by}\n```Before: {b}\nAfter: {a}```")

        if roles_changed:
            ch = await self._get_channel(before.guild.id, "role_update")
            if ch:
                added = [r for r in after.roles if r not in before.roles]
                removed = [r for r in before.roles if r not in after.roles]
                for role in added:
                    await self._send(ch, f"{_user(after)} role added {_role(role)}")
                for role in removed:
                    await self._send(ch, f"{_user(after)} role removed {_role(role)}")

    # ── voice_join / voice_leave / voice_move ─────────────────────────────────

    @commands.Cog.listener()
    async def _voice_channel_log(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        """Log join, leave, move."""
        guild_id = member.guild.id
        if before.channel is None and after.channel is not None:
            ch = await self._get_channel(guild_id, "voice_join")
            if ch:
                await self._send(ch, f"{_user(member)} joined {_ch(after.channel)}")
        elif before.channel is not None and after.channel is None:
            disconnector: discord.User | discord.Member | None = None
            with contextlib.suppress(discord.HTTPException, discord.Forbidden):
                now = discord.utils.utcnow()
                async for entry in member.guild.audit_logs(limit=5, action=discord.AuditLogAction.member_disconnect):
                    age = (now - entry.created_at).total_seconds()
                    if age > 3:
                        break
                    if (
                        entry.user
                        and entry.user.id != member.id
                        and getattr(entry.target, "id", None) == member.id
                    ):
                        disconnector = entry.user
                        break
            ch = await self._get_channel(guild_id, "voice_leave")
            if ch:
                by = f" by {_user(disconnector)}" if disconnector else ""
                await self._send(ch, f"{_user(member)} disconnected{by} from {_ch(before.channel)}")
        elif (
            before.channel is not None
            and after.channel is not None
            and before.channel.id != after.channel.id
        ):
            ch = await self._get_channel(guild_id, "voice_move")
            if ch:
                await self._send(ch, f"{_user(member)} moved from {_ch(before.channel)} to {_ch(after.channel)}")

    async def _voice_state_log(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        """Log server mute/deafen changes."""
        guild_id = member.guild.id
        if before.mute != after.mute:
            ch = await self._get_channel(guild_id, "voice_server_mute")
            if ch:
                mod = await self._audit_user(member.guild, discord.AuditLogAction.member_update, member.id)
                by = f" by {_user(mod)}" if mod and mod.id != member.id else ""
                state = "server muted" if after.mute else "server unmuted"
                await self._send(ch, f"{_user(member)} {state}{by}")
        if before.deaf != after.deaf:
            ch = await self._get_channel(guild_id, "voice_server_deafen")
            if ch:
                mod = await self._audit_user(member.guild, discord.AuditLogAction.member_update, member.id)
                by = f" by {_user(mod)}" if mod and mod.id != member.id else ""
                state = "server deafened" if after.deaf else "server undeafened"
                await self._send(ch, f"{_user(member)} {state}{by}")

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        """Log voice join, leave, move, mute, and deafen."""
        if member.bot:
            return
        await self._voice_channel_log(member, before, after)
        await self._voice_state_log(member, before, after)

    # ── avatar / username change ──────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_user_update(self, before: discord.User, after: discord.User) -> None:
        """Log avatar and username changes for members in shared guilds."""
        shared_guilds = [g for g in self.bot.guilds if g.get_member(after.id)]

        if before.avatar != after.avatar:
            for guild in shared_guilds:
                ch = await self._get_channel(guild.id, "avatar_change")
                if ch:
                    avatar_url = after.display_avatar.url
                    await self._send(ch, f"{_user(after)} changed avatar {avatar_url}")

        if before.name != after.name or before.discriminator != after.discriminator:
            for guild in shared_guilds:
                ch = await self._get_channel(guild.id, "username_change")
                if ch:
                    await self._send(ch, f"{_user(after)} username changed\n```Before: {before}\nAfter: {after}```")

    # ── guild_update ──────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_guild_update(self, before: discord.Guild, after: discord.Guild) -> None:
        """Log server-level changes."""
        ch = await self._get_channel(after.id, "guild_update")
        if ch is None:
            return

        mod = await self._audit_user(after, discord.AuditLogAction.guild_update, after.id)
        by = f" by {_user(mod)}" if mod else ""

        if before.name != after.name:
            await self._send(ch, f"server name changed{by}\n```Before: {before.name}\nAfter: {after.name}```")
        if before.icon != after.icon:
            await self._send(ch, f"server icon changed{by}")
        if before.description != after.description:
            b = before.description or "none"
            a = after.description or "none"
            await self._send(ch, f"server description changed{by}\n```Before: {b}\nAfter: {a}```")
        if before.verification_level != after.verification_level:
            await self._send(ch, f"verification level changed{by} - `{before.verification_level}` → `{after.verification_level}`")
        if before.explicit_content_filter != after.explicit_content_filter:
            await self._send(ch, f"explicit content filter changed{by} - `{before.explicit_content_filter}` → `{after.explicit_content_filter}`")

    # ── emoji_update ──────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_guild_emojis_update(
        self,
        guild: discord.Guild,
        before: list[discord.Emoji],
        after: list[discord.Emoji],
    ) -> None:
        """Log emoji additions and removals."""
        ch = await self._get_channel(guild.id, "emoji_update")
        if ch is None:
            return

        before_ids = {e.id for e in before}
        after_ids = {e.id for e in after}
        added = [e for e in after if e.id not in before_ids]
        removed = [e for e in before if e.id not in after_ids]

        for emoji in added:
            await self._send(ch, f"emoji `:{emoji.name}:` (`{emoji.id}`) added")
        for emoji in removed:
            await self._send(ch, f"emoji `:{emoji.name}:` (`{emoji.id}`) removed")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ServerLogger(bot))
