from __future__ import annotations

import base64
import contextlib
import hashlib
import hmac
import json
import time
from datetime import timezone
from typing import TYPE_CHECKING

import aiohttp
import discord
from aiohttp import web

from src.config.env import BOT_USER_ID, DISCORD_CLIENT_SECRET, SESSION_SECRET
from src.core.storage.alias import get_guild_aliases, remove_guild_alias, set_guild_alias
from src.core.storage.audit import get_audit_entries, record_audit
from src.core.storage.autonick import (
    MAX_AUTONICK_RULES,
    add_autonick_config,
    build_autonick_config,
    get_autonick_configs,
    remove_autonick_config,
    toggle_autonick_config,
)
from src.core.storage.guilds import get_guild_settings_document
from src.core.storage.logs import (
    CATEGORIES,
    LOG_TYPES,
    TYPE_LABELS,
    get_log_config,
    remove_log_channel,
    set_log_channel,
)
from src.core.storage.prefix import clear_guild_prefix, get_guild_prefix, set_guild_prefix
from src.core.storage.slowmode import (
    MAX_AUTO_CHANNELS,
    disable_auto_slowmode,
    enable_auto_slowmode,
    get_auto_slowmode_channels,
)
from src.core.storage.statusrole import (
    disable_statusrole,
    get_statusrole_config,
    reset_statusrole,
    save_statusrole_config,
)
from src.core.storage.sticky import MAX_STICKIES_PER_GUILD
from src.core.web.catalog import build_command_catalog

_MAX_ALIAS_NAME = 32
_MAX_ALIAS_TARGET = 200

if TYPE_CHECKING:
    from src.core.bot import Tether

_SESSION_TTL = 7 * 24 * 3600
_PROTECTED_COMMANDS = {"command enable", "command disable"}


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def create_session_token(user_id: int) -> str:
    payload_b64 = _b64encode(json.dumps({"uid": user_id, "exp": int(time.time()) + _SESSION_TTL}).encode())
    signature = hmac.new(SESSION_SECRET.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{signature}"


def verify_session_token(token: str) -> int | None:
    try:
        payload_b64, signature = token.split(".", 1)
    except ValueError:
        return None

    expected = hmac.new(SESSION_SECRET.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return None

    try:
        payload = json.loads(_b64decode(payload_b64))
    except (ValueError, json.JSONDecodeError):
        return None

    if payload.get("exp", 0) < time.time():
        return None

    uid = payload.get("uid")
    return uid if isinstance(uid, int) else None


def _require_dashboard_configured() -> None:
    if not DISCORD_CLIENT_SECRET or not SESSION_SECRET:
        raise web.HTTPServiceUnavailable(text="Dashboard is not configured")


def _require_user(request: web.Request) -> int:
    _require_dashboard_configured()
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise web.HTTPUnauthorized(text="Missing session token")

    user_id = verify_session_token(auth.removeprefix("Bearer "))
    if user_id is None:
        raise web.HTTPUnauthorized(text="Invalid or expired session")
    return user_id


def _guild_id_from_request(request: web.Request) -> int:
    try:
        return int(request.match_info["guild_id"])
    except ValueError:
        raise web.HTTPBadRequest(text="Invalid guild id") from None


async def _member_is_admin(guild: discord.Guild, user_id: int, *, fallback_to_api: bool = True) -> bool:
    # ponytail: the members intent is enabled (src/core/bot.py), so guild.get_member
    # is a reliable cache read with no network call. The fetch_member fallback exists
    # only for the single-guild path (right after startup, before chunking finishes);
    # never use it in the bulk "which guilds can this user manage" loop, or checking
    # N guilds means N sequential Discord API calls.
    member = guild.get_member(user_id)
    if member is None and fallback_to_api:
        try:
            member = await guild.fetch_member(user_id)
        except discord.HTTPException:
            return False
    if member is None:
        return False
    return member.guild_permissions.administrator


async def _audit(
    bot: "Tether",
    guild_id: int,
    user_id: int,
    *,
    setting: str,
    action: str,
    detail: str = "",
    before: str | None = None,
    after: str | None = None,
) -> None:
    """Record a dashboard-side change, resolving the actor's name at write time."""
    user = bot.get_user(user_id)
    await record_audit(
        bot,
        guild_id,
        setting=setting,
        action=action,
        detail=detail,
        actor_id=user_id,
        actor_name=user.name if user else None,
        before=before,
        after=after,
        source="dashboard",
    )


def _channel_label(guild: discord.Guild, channel_id: int | None) -> str:
    if channel_id is None:
        return "Not logged"
    channel = guild.get_channel_or_thread(channel_id)
    return f"#{channel.name}" if channel else f"#{channel_id}"


async def _require_managed_guild(bot: "Tether", request: web.Request, user_id: int) -> discord.Guild:
    guild_id = _guild_id_from_request(request)
    guild = bot.get_guild(guild_id)
    if guild is None or not await _member_is_admin(guild, user_id):
        raise web.HTTPForbidden(text="You don't have permission to manage this server")
    return guild


async def oauth_token(request: web.Request) -> web.Response:
    _require_dashboard_configured()

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    code = body.get("code")
    redirect_uri = body.get("redirect_uri")
    if not code or not redirect_uri:
        raise web.HTTPBadRequest(text="code and redirect_uri are required")

    async with aiohttp.ClientSession() as session:
        token_resp = await session.post(
            "https://discord.com/api/oauth2/token",
            data={
                "client_id": str(BOT_USER_ID),
                "client_secret": DISCORD_CLIENT_SECRET,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
            },
        )
        if token_resp.status != 200:
            raise web.HTTPUnauthorized(text="Discord rejected the authorization code")
        token_data = await token_resp.json()

        user_resp = await session.get(
            "https://discord.com/api/users/@me",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        )
        if user_resp.status != 200:
            raise web.HTTPUnauthorized(text="Could not fetch Discord user")
        user_data = await user_resp.json()

    user_id = int(user_data["id"])
    avatar_url = (
        f"https://cdn.discordapp.com/avatars/{user_id}/{user_data['avatar']}.png" if user_data.get("avatar") else None
    )

    return web.json_response(
        {
            "token": create_session_token(user_id),
            "user": {"id": str(user_id), "username": user_data.get("username"), "avatar_url": avatar_url},
        }
    )


async def dashboard_guilds(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)

    guilds = []
    for guild in bot.guilds:
        if await _member_is_admin(guild, user_id, fallback_to_api=False):
            guilds.append(
                {
                    "id": str(guild.id),
                    "name": guild.name,
                    "icon_url": guild.icon.url if guild.icon else None,
                }
            )
    return web.json_response(guilds)


async def dashboard_guild_config(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    doc = await get_guild_settings_document(bot, guild.id)
    disabled_commands = set(doc.get("disabled_commands", []))
    disabled_categories = set(doc.get("disabled_categories", []))

    catalog = build_command_catalog(bot)
    commands = [{**cmd, "enabled": cmd["name"] not in disabled_commands} for cmd in catalog]
    categories = {cmd["category"] for cmd in catalog}
    category_enabled = {cat: cat not in disabled_categories for cat in categories}

    return web.json_response(
        {
            "guild": {"id": str(guild.id), "name": guild.name},
            "categories": category_enabled,
            "commands": commands,
        }
    )


async def dashboard_guild_config_update(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    enabled = body.get("enabled")
    if not isinstance(enabled, bool):
        raise web.HTTPBadRequest(text="enabled (bool) is required")

    if "category" in body:
        category = body.get("category")
        valid_categories = {cmd["category"] for cmd in build_command_catalog(bot)}
        if not isinstance(category, str) or category not in valid_categories:
            raise web.HTTPBadRequest(text="Unknown category")

        if enabled:
            await bot.guild_commands.enable_category(guild.id, category)
        else:
            await bot.guild_commands.disable_category(guild.id, category)

        await _audit(
            bot,
            guild.id,
            user_id,
            setting="modules",
            action="enabled" if enabled else "disabled",
            detail=f"the {category} module",
        )
        return web.json_response({"ok": True})

    command_name = body.get("command")
    if not isinstance(command_name, str):
        raise web.HTTPBadRequest(text="command (str) is required")

    if command_name in _PROTECTED_COMMANDS:
        raise web.HTTPForbidden(text="This command cannot be toggled")
    if bot.get_command(command_name) is None:
        raise web.HTTPBadRequest(text="Unknown command")

    if enabled:
        await bot.guild_commands.enable(guild.id, command_name)
    else:
        await bot.guild_commands.disable(guild.id, command_name)

    await _audit(
        bot,
        guild.id,
        user_id,
        setting="modules",
        action="enabled" if enabled else "disabled",
        detail=f"/{command_name}",
    )
    return web.json_response({"ok": True})


async def dashboard_log_config(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    cfg = await get_log_config(bot, guild.id)

    categories = [
        {
            "name": name,
            "types": [
                {"type": t, "label": TYPE_LABELS.get(t, t), "channel_id": str(cfg[t]) if cfg.get(t) else None}
                for t in types
            ],
        }
        for name, types in CATEGORIES.items()
    ]

    channels = [
        {"id": str(c.id), "name": c.name}
        for c in guild.text_channels
        if c.permissions_for(guild.me).send_messages
    ]

    return web.json_response({"categories": categories, "channels": channels})


async def dashboard_log_config_update(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    log_type = body.get("type")
    channel_id = body.get("channel_id")
    if log_type not in LOG_TYPES:
        raise web.HTTPBadRequest(text="Unknown log type")

    previous = _channel_label(guild, (await get_log_config(bot, guild.id)).get(log_type))

    if channel_id is None:
        await remove_log_channel(bot, guild.id, log_type)
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="log",
            action="stopped logging",
            detail=TYPE_LABELS.get(log_type, log_type),
            before=previous,
            after="Not logged",
        )
        return web.json_response({"ok": True})

    try:
        channel_id = int(channel_id)
    except (TypeError, ValueError):
        raise web.HTTPBadRequest(text="channel_id must be an id or null") from None

    channel = guild.get_channel(channel_id)
    if not isinstance(channel, discord.TextChannel) or not channel.permissions_for(guild.me).send_messages:
        raise web.HTTPBadRequest(text="Cannot send messages in that channel")

    await set_log_channel(bot, guild.id, log_type, channel_id)
    await _audit(
        bot,
        guild.id,
        user_id,
        setting="log",
        action="routed",
        detail=f"{TYPE_LABELS.get(log_type, log_type)} to #{channel.name}",
        before=previous,
        after=f"#{channel.name}",
    )
    return web.json_response({"ok": True})


async def dashboard_alias_config(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    aliases = await get_guild_aliases(bot, guild.id)
    return web.json_response({"aliases": [{"name": k, "target": v} for k, v in sorted(aliases.items())]})


async def dashboard_alias_config_update(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    name = body.get("name")
    if not isinstance(name, str) or not name.strip():
        raise web.HTTPBadRequest(text="name is required")
    name = name.strip().lower()

    target = body.get("target")

    if target is None:
        existing = (await get_guild_aliases(bot, guild.id)).get(name)
        removed = await remove_guild_alias(bot, guild.id, name)
        if not removed:
            raise web.HTTPBadRequest(text=f"No alias named '{name}' exists")
        bot.invalidate_aliases(guild.id)
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="alias",
            action="removed",
            detail=f"the alias /{name}",
            before=existing,
        )
        return web.json_response({"ok": True})

    if not isinstance(target, str):
        raise web.HTTPBadRequest(text="target must be a string or null")

    # ponytail: these checks mirror src/cogs/admin/alias.py's `alias add` command
    # exactly, so a name/target valid here is valid there and vice versa.
    if " " in name:
        raise web.HTTPBadRequest(text="Alias name cannot contain spaces")
    if len(name) > _MAX_ALIAS_NAME:
        raise web.HTTPBadRequest(text=f"Alias name must be {_MAX_ALIAS_NAME} characters or fewer")

    target = target.strip()
    target_parts = target.split()
    if not target_parts:
        raise web.HTTPBadRequest(text="Alias target cannot be empty")
    if len(target) > _MAX_ALIAS_TARGET:
        raise web.HTTPBadRequest(text=f"Alias target must be {_MAX_ALIAS_TARGET} characters or fewer")
    if bot.get_command(name):
        raise web.HTTPBadRequest(text=f"'{name}' conflicts with an existing command")
    if bot.get_command(target_parts[0]) is None:
        raise web.HTTPBadRequest(text=f"'{target_parts[0]}' does not exist")

    existing = (await get_guild_aliases(bot, guild.id)).get(name)
    await set_guild_alias(bot, guild.id, name, target)
    bot.invalidate_aliases(guild.id)
    await _audit(
        bot,
        guild.id,
        user_id,
        setting="alias",
        action="updated" if existing else "created",
        detail=f"the alias /{name}",
        before=existing,
        after=target if existing else None,
    )
    return web.json_response({"ok": True})


async def dashboard_prefix_config(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    prefix = await get_guild_prefix(bot, guild.id)
    return web.json_response({"prefix": prefix, "default_prefix": bot.default_prefix})


async def dashboard_prefix_config_update(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    prefix = body.get("prefix")
    previous = await get_guild_prefix(bot, guild.id)

    if prefix is None:
        await clear_guild_prefix(bot, guild.id)
        bot.invalidate_prefix(guild.id)
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="prefix",
            action="reset the prefix",
            before=previous,
            after=bot.default_prefix,
        )
        return web.json_response({"ok": True})

    if not isinstance(prefix, str):
        raise web.HTTPBadRequest(text="prefix must be a string or null")

    prefix = prefix.strip()
    if not prefix or len(prefix) > 10:
        raise web.HTTPBadRequest(text="Prefix must be 1-10 non-whitespace characters")

    await set_guild_prefix(bot, guild.id, prefix)
    bot.invalidate_prefix(guild.id)
    await _audit(
        bot,
        guild.id,
        user_id,
        setting="prefix",
        action="changed the prefix",
        before=previous or bot.default_prefix,
        after=prefix,
    )
    return web.json_response({"ok": True})


def _sticky_cog(bot: "Tether"):
    cog = bot.get_cog("Sticky")
    if cog is None:
        raise web.HTTPServiceUnavailable(text="Sticky module is not loaded")
    return cog


async def dashboard_sticky_config(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)
    cog = _sticky_cog(bot)

    stickies = []
    for channel_id, data in cog.cache.get(guild.id, {}).items():
        channel = guild.get_channel_or_thread(channel_id)
        stickies.append(
            {
                "channel_id": str(channel_id),
                "channel_name": channel.name if channel else None,
                "content": data["content"],
                "is_active": data["is_active"],
            }
        )

    channels = [
        {"id": str(c.id), "name": c.name}
        for c in guild.text_channels
        if c.permissions_for(guild.me).send_messages
    ]

    return web.json_response({"stickies": stickies, "channels": channels, "max": MAX_STICKIES_PER_GUILD})


async def dashboard_sticky_config_update(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)
    # ponytail: routes through the Sticky cog's own methods (not the storage
    # functions directly) because the cog keeps an in-memory cache that actually
    # drives message-sending. Writing to storage alone would desync that cache
    # until the next bot restart.
    cog = _sticky_cog(bot)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    try:
        channel_id = int(body.get("channel_id"))
    except (TypeError, ValueError):
        raise web.HTTPBadRequest(text="channel_id is required") from None

    action = body.get("action")

    if action == "remove":
        data = cog.cache.get(guild.id, {}).get(channel_id)
        channel = guild.get_channel_or_thread(channel_id)
        if data and data.get("last_message_id") and channel:
            with contextlib.suppress(discord.HTTPException):
                msg = await channel.fetch_message(data["last_message_id"])
                await msg.delete()
        await cog._remove_sticky(guild.id, channel_id)
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="sticky",
            action="removed",
            detail=f"the sticky message in {_channel_label(guild, channel_id)}",
        )
        return web.json_response({"ok": True})

    if action == "move":
        try:
            new_channel_id = int(body.get("new_channel_id"))
        except (TypeError, ValueError):
            raise web.HTTPBadRequest(text="new_channel_id is required") from None

        new_channel = guild.get_channel(new_channel_id)
        if not isinstance(new_channel, discord.TextChannel) or not new_channel.permissions_for(guild.me).send_messages:
            raise web.HTTPBadRequest(text="Cannot send messages in that channel")

        old_data = cog.cache.get(guild.id, {}).get(channel_id)
        old_channel = guild.get_channel_or_thread(channel_id)
        if old_data and old_data.get("last_message_id") and old_channel:
            with contextlib.suppress(discord.HTTPException):
                msg = await old_channel.fetch_message(old_data["last_message_id"])
                await msg.delete()

        success = await cog._move_sticky(guild.id, channel_id, new_channel_id)
        if not success:
            raise web.HTTPBadRequest(text="That channel already has a sticky message, or the sticky no longer exists")
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="sticky",
            action="moved",
            detail="a sticky message",
            before=_channel_label(guild, channel_id),
            after=_channel_label(guild, new_channel_id),
        )
        return web.json_response({"ok": True})

    if action == "toggle":
        active = body.get("active")
        if not isinstance(active, bool):
            raise web.HTTPBadRequest(text="active (bool) is required")
        success = await cog._set_active(guild.id, channel_id, active)
        if not success:
            raise web.HTTPBadRequest(text="No sticky exists in that channel")
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="sticky",
            action="resumed" if active else "paused",
            detail=f"the sticky message in {_channel_label(guild, channel_id)}",
        )
        return web.json_response({"ok": True})

    if action == "set":
        content = body.get("content")
        if not isinstance(content, str) or not content.strip():
            raise web.HTTPBadRequest(text="content is required")
        channel = guild.get_channel(channel_id)
        if not isinstance(channel, discord.TextChannel) or not channel.permissions_for(guild.me).send_messages:
            raise web.HTTPBadRequest(text="Cannot send messages in that channel")
        success = await cog._set_sticky(guild.id, channel_id, content.strip())
        if not success:
            raise web.HTTPBadRequest(text=f"Maximum of {MAX_STICKIES_PER_GUILD} sticky channels per server")
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="sticky",
            action="set",
            detail=f"the sticky message in {_channel_label(guild, channel_id)}",
        )
        return web.json_response({"ok": True})

    raise web.HTTPBadRequest(text="Unknown action")


async def dashboard_autonick_config(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    configs = await get_autonick_configs(bot, guild.id)
    rules = []
    for cfg in sorted(configs, key=lambda c: (c["priority"], c["id"])):
        role = guild.get_role(cfg["role_id"]) if cfg.get("role_id") else None
        rules.append(
            {
                "id": cfg["id"],
                "enabled": cfg["enabled"],
                "target": cfg["target"],
                "trigger": cfg["trigger"],
                "role_id": str(cfg["role_id"]) if cfg.get("role_id") else None,
                "role_name": role.name if role else None,
                "prefix": cfg.get("prefix"),
                "suffix": cfg.get("suffix"),
            }
        )

    member = guild.get_member(user_id)
    roles = []
    if guild.me and member:
        roles = [
            {"id": str(r.id), "name": r.name}
            for r in guild.roles
            if not r.is_default() and r < guild.me.top_role and r < member.top_role
        ]

    return web.json_response({"rules": rules, "roles": roles, "max": MAX_AUTONICK_RULES})


async def dashboard_autonick_config_update(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    action = body.get("action")

    if action == "toggle":
        rule_id = body.get("id")
        if not isinstance(rule_id, str) or not await toggle_autonick_config(bot, guild.id, rule_id):
            raise web.HTTPBadRequest(text="Rule not found")
        await _audit(bot, guild.id, user_id, setting="autonick", action="toggled", detail="a nickname rule")
        return web.json_response({"ok": True})

    if action == "remove":
        rule_id = body.get("id")
        if not isinstance(rule_id, str) or not await remove_autonick_config(bot, guild.id, rule_id):
            raise web.HTTPBadRequest(text="Rule not found")
        await _audit(bot, guild.id, user_id, setting="autonick", action="removed", detail="a nickname rule")
        return web.json_response({"ok": True})

    if action != "create":
        raise web.HTTPBadRequest(text="Unknown action")

    # ponytail: mirrors src/core/views/autonick.py's AutoNickBuilder confirm step exactly.
    target = body.get("target")
    trigger = body.get("trigger")
    if target not in {"user", "bot", "all"}:
        raise web.HTTPBadRequest(text="Invalid target")
    if trigger not in {"join", "role_add", "role_remove"}:
        raise web.HTTPBadRequest(text="Invalid trigger")

    role_id = None
    if trigger in ("role_add", "role_remove"):
        try:
            role_id = int(body.get("role_id"))
        except (TypeError, ValueError):
            raise web.HTTPBadRequest(text="role_id is required for this trigger") from None

        role = guild.get_role(role_id)
        member = guild.get_member(user_id)
        if (
            role is None
            or role.is_default()
            or guild.me is None
            or role >= guild.me.top_role
            or (member and role >= member.top_role)
        ):
            raise web.HTTPBadRequest(text="Invalid role")

    prefix = body.get("prefix") or None
    suffix = body.get("suffix") or None
    if prefix is not None and len(prefix) > 16:
        raise web.HTTPBadRequest(text="Prefix must be 16 characters or fewer")
    if suffix is not None and len(suffix) > 16:
        raise web.HTTPBadRequest(text="Suffix must be 16 characters or fewer")

    formatted_prefix = f"{prefix} " if prefix and not prefix.endswith(" ") else (prefix or "")
    formatted_suffix = f" {suffix}" if suffix and not suffix.startswith(" ") else (suffix or "")
    if len(formatted_prefix) + len(formatted_suffix) >= 32:
        raise web.HTTPBadRequest(text="Prefix and suffix combined exceed the nickname limit")

    priority = 1 if trigger in ("role_add", "role_remove") else 10
    config = build_autonick_config(
        target=target, trigger=trigger, role_id=role_id, prefix=prefix, suffix=suffix, priority=priority
    )
    if not await add_autonick_config(bot, guild.id, config):
        raise web.HTTPBadRequest(text=f"Maximum of {MAX_AUTONICK_RULES} rules, or an identical rule already exists")

    await _audit(
        bot,
        guild.id,
        user_id,
        setting="autonick",
        action="created",
        detail=f"a nickname rule on {trigger}",
    )
    return web.json_response({"ok": True, "id": config["id"]})


async def dashboard_statusrole_config(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    config = await get_statusrole_config(bot, guild.id)
    cfg_out = None
    if config:
        role = guild.get_role(config["role_id"]) if config.get("role_id") else None
        log_channel = guild.get_channel(config["log_channel_id"]) if config.get("log_channel_id") else None
        condition = config.get("condition", {})
        cfg_out = {
            "enabled": bool(config.get("enabled")),
            "role_id": str(config["role_id"]) if config.get("role_id") else None,
            "role_name": role.name if role else None,
            "condition_type": condition.get("type", "invite"),
            "condition_value": condition.get("value"),
            "log_channel_id": str(config["log_channel_id"]) if config.get("log_channel_id") else None,
            "log_channel_name": log_channel.name if log_channel else None,
        }

    roles = [
        {"id": str(r.id), "name": r.name} for r in guild.roles if not r.is_default() and guild.me and r < guild.me.top_role
    ]
    channels = [{"id": str(c.id), "name": c.name} for c in guild.text_channels]

    return web.json_response({"config": cfg_out, "roles": roles, "channels": channels})


async def dashboard_statusrole_config_update(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    action = body.get("action")
    cog = bot.get_cog("StatusRole")

    if action == "disable":
        await disable_statusrole(bot, guild.id)
        if cog:
            await cog.update_cache(guild.id, await get_statusrole_config(bot, guild.id))
        await _audit(bot, guild.id, user_id, setting="statusrole", action="paused", detail="the status role")
        return web.json_response({"ok": True})

    if action == "reset":
        await reset_statusrole(bot, guild.id)
        if cog:
            await cog.update_cache(guild.id, None)
        await _audit(bot, guild.id, user_id, setting="statusrole", action="reset", detail="the status role")
        return web.json_response({"ok": True})

    if action != "save":
        raise web.HTTPBadRequest(text="Unknown action")

    try:
        role_id = int(body.get("role_id"))
    except (TypeError, ValueError):
        raise web.HTTPBadRequest(text="role_id is required") from None

    role = guild.get_role(role_id)
    if role is None or role.is_default() or guild.me is None or role >= guild.me.top_role:
        raise web.HTTPBadRequest(text="Invalid role")

    condition_type = body.get("condition_type")
    condition_value = body.get("condition_value")
    if condition_type == "text":
        if not isinstance(condition_value, str) or not condition_value.strip():
            raise web.HTTPBadRequest(text="condition_value is required for a text condition")
        condition_value = condition_value.strip()[:200]
    else:
        condition_type = "invite"
        condition_value = None

    log_channel_id = body.get("log_channel_id")
    if log_channel_id is not None:
        try:
            log_channel_id = int(log_channel_id)
        except (TypeError, ValueError):
            raise web.HTTPBadRequest(text="log_channel_id must be an id or null") from None
        channel = guild.get_channel(log_channel_id)
        if not isinstance(channel, discord.TextChannel):
            raise web.HTTPBadRequest(text="Invalid log channel")

    config = {
        "enabled": True,
        "role_id": role_id,
        "log_channel_id": log_channel_id,
        "condition": {"type": condition_type, "value": condition_value},
    }
    await save_statusrole_config(bot, guild.id, config)
    if cog:
        await cog.update_cache(guild.id, config)

    await _audit(
        bot,
        guild.id,
        user_id,
        setting="statusrole",
        action="set the status role to",
        detail=f"@{role.name}",
    )
    return web.json_response({"ok": True})


async def dashboard_slowmode_config(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    channel_ids = await get_auto_slowmode_channels(bot, guild.id)
    active_ids = set(channel_ids)
    active = [{"id": str(cid), "name": ch.name} for cid in channel_ids if (ch := guild.get_channel(cid))]
    available = [{"id": str(c.id), "name": c.name} for c in guild.text_channels if c.id not in active_ids]

    return web.json_response({"channels": active, "available_channels": available, "max": MAX_AUTO_CHANNELS})


async def dashboard_slowmode_config_update(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise web.HTTPBadRequest(text="Invalid JSON body") from None

    try:
        channel_id = int(body.get("channel_id"))
    except (TypeError, ValueError):
        raise web.HTTPBadRequest(text="channel_id is required") from None

    enabled = body.get("enabled")
    if not isinstance(enabled, bool):
        raise web.HTTPBadRequest(text="enabled (bool) is required")

    channel = guild.get_channel(channel_id)
    if not isinstance(channel, discord.TextChannel):
        raise web.HTTPBadRequest(text="Invalid channel")

    cog = bot.get_cog("Slowmode")

    if enabled:
        if not await enable_auto_slowmode(bot, guild.id, channel_id):
            raise web.HTTPBadRequest(text=f"Maximum of {MAX_AUTO_CHANNELS} channels")
        if cog:
            cog.auto_channels.add(channel_id)
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="slowmode",
            action="enabled",
            detail=f"adaptive slowmode in #{channel.name}",
        )
    else:
        await disable_auto_slowmode(bot, guild.id, channel_id)
        if cog:
            cog.auto_channels.discard(channel_id)
        # ponytail: mirrors `slowmode off` resetting the channel's actual
        # slowmode delay, not just forgetting it was ever automatic.
        with contextlib.suppress(discord.HTTPException):
            await channel.edit(slowmode_delay=0)
        await _audit(
            bot,
            guild.id,
            user_id,
            setting="slowmode",
            action="disabled",
            detail=f"adaptive slowmode in #{channel.name}",
        )

    return web.json_response({"ok": True})


_AUDIT_DEFAULT_LIMIT = 50
_AUDIT_MAX_LIMIT = 100


def _audit_entry_json(bot: "Tether", doc: dict) -> dict:
    actor_id = doc.get("actor_id")
    actor = None
    if actor_id is not None:
        user = bot.get_user(actor_id)
        actor = {
            "id": str(actor_id),
            # The stored name is the fallback: a user who left is still named.
            "username": user.name if user else doc.get("actor_name"),
            "avatar_url": str(user.display_avatar.url) if user else None,
        }

    at = doc.get("at")
    return {
        "id": str(doc["_id"]),
        # Mongo hands back naive UTC; the browser needs the offset to parse it.
        "at": at.replace(tzinfo=timezone.utc).isoformat() if at else None,
        "actor": actor,
        "setting": doc.get("setting", ""),
        "action": doc.get("action", ""),
        "detail": doc.get("detail", ""),
        "before": doc.get("before"),
        "after": doc.get("after"),
        "source": doc.get("source", "dashboard"),
    }


async def dashboard_audit(request: web.Request) -> web.Response:
    bot: Tether = request.app["bot"]
    user_id = _require_user(request)
    guild = await _require_managed_guild(bot, request, user_id)

    try:
        limit = int(request.query.get("limit", _AUDIT_DEFAULT_LIMIT))
    except ValueError:
        raise web.HTTPBadRequest(text="limit must be a number") from None
    limit = max(1, min(limit, _AUDIT_MAX_LIMIT))

    try:
        docs, next_cursor = await get_audit_entries(
            bot, guild.id, limit=limit, cursor=request.query.get("cursor")
        )
    except ValueError:
        raise web.HTTPBadRequest(text="Invalid cursor") from None

    return web.json_response(
        {
            "entries": [_audit_entry_json(bot, doc) for doc in docs],
            "next_cursor": next_cursor,
        }
    )
