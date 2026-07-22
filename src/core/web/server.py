from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from typing import TYPE_CHECKING

import aiohttp
from aiohttp import web

from src.config.env import VOTE_AUTH_HEADER, VOTE_AUTH_MODE, VOTE_TRACKER_SIGNATURE, WEB_PORT
from src.constants.emojis import SYSTEM_EMOJIS
from src.core.storage.updatelog import get_active_updatelog
from src.core.storage.votes import apply_webhook_vote, mark_webhook_processed

if TYPE_CHECKING:
    from src.core.bot import Tether

log = logging.getLogger(__name__)

_favicon_cache: bytes | None = None
_favicon_content_type: str = "image/png"


def _verify_signature(request: web.Request, raw_body: bytes) -> bool:
    timestamp = request.headers.get("X-VT-Timestamp", "")
    signature = request.headers.get("X-VT-Signature", "")

    if not timestamp or not signature or not VOTE_TRACKER_SIGNATURE or not raw_body:
        return False

    expected = hmac.new(
        VOTE_TRACKER_SIGNATURE.encode(),
        f"{timestamp}.".encode() + raw_body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected, signature)


def _verify_auth_header(request: web.Request) -> bool:
    if not VOTE_AUTH_HEADER:
        return False

    return request.headers.get("Authorization") == f"Bearer {VOTE_AUTH_HEADER}"


def _auth_ok(request: web.Request, raw_body: bytes) -> bool:
    if VOTE_AUTH_MODE == "SIGNATURE":
        return _verify_signature(request, raw_body)
    return _verify_auth_header(request)


async def health(_: web.Request) -> web.Response:
    return web.Response(text="Tether OK!")


async def updatelog(request: web.Request) -> web.Response:
    bot = request.app["bot"]

    doc = await get_active_updatelog(bot)
    if doc is None:
        return web.json_response(None)

    embed_data = doc.get("embed_data", {})
    return web.json_response(
        {
            "title": embed_data.get("title"),
            "description": embed_data.get("description"),
            "fields": embed_data.get("fields", []),
            "color": embed_data.get("color"),
            "timestamp": embed_data.get("timestamp"),
        }
    )


async def stats(request: web.Request) -> web.Response:
    bot = request.app["bot"]

    guild_count = len(bot.guilds)
    member_count = sum(g.member_count or 0 for g in bot.guilds)
    latency_ms = round(bot.latency * 1000)
    command_count = len({
        c.qualified_name for c in bot.walk_commands()
        if not c.hidden and (c.cog is None or "developer" not in c.cog.__module__)
    })

    stats_cog = bot.cogs.get("Stats")
    if stats_cog and hasattr(stats_cog, "start_time"):
        uptime_seconds = int(time.time() - stats_cog.start_time)
        h, rem = divmod(uptime_seconds, 3600)
        m, s = divmod(rem, 60)
        uptime = f"{h}h {m}m" if h else f"{m}m {s}s"
    else:
        uptime = "N/A"

    avatar_url = str(bot.user.display_avatar.url) if bot.user else ""

    return web.json_response(
        {
            "guilds": guild_count,
            "members": member_count,
            "commands": command_count,
            "latency_ms": latency_ms,
            "uptime": uptime,
            "avatar_url": avatar_url,
        }
    )


async def favicon(request: web.Request) -> web.Response:
    global _favicon_cache, _favicon_content_type

    if _favicon_cache is not None:
        return web.Response(body=_favicon_cache, content_type=_favicon_content_type)

    bot = request.app["bot"]
    if not bot.user:
        return web.Response(status=404)

    url = str(bot.user.display_avatar.url)
    async with aiohttp.ClientSession() as session, session.get(url) as resp:
        data = await resp.read()
        content_type = resp.headers.get("Content-Type", "image/png")

    _favicon_cache = data
    _favicon_content_type = content_type
    return web.Response(body=data, content_type=content_type)


async def votetracker_webhook(request: web.Request) -> web.Response:
    raw_body = await request.read()

    if not _auth_ok(request, raw_body):
        log.warning("[%s]: Auth Failed: %s", SYSTEM_EMOJIS.failed, request.headers.get("X-VT-Delivery-Id", "?"))
        return web.Response(status=401, text="Unauthorized")

    try:
        payload = json.loads(raw_body)
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    event_type = payload.get("event_type")
    occurred_at = payload.get("occurred_at")
    data = payload.get("data", {})
    attempt = request.headers.get("X-VT-Attempt", "1")
    delivery_id = data.get("id")

    log.info("[%s]: Webhook | %s | %s | %s", SYSTEM_EMOJIS.loading, event_type, delivery_id, attempt)

    bot = request.app["bot"]

    if delivery_id:
        try:
            if not await mark_webhook_processed(bot, delivery_id, event_type):
                return web.Response(status=200)
        except Exception:
            log.exception("[%s]: Failed: %s", SYSTEM_EMOJIS.failed, delivery_id)
            return web.Response(status=500)

    try:
        match event_type:
            case "VOTE_CREATED":
                await _handle_vote_created(bot, data, occurred_at)

            case "WEBHOOK_TEST":
                log.info("[%s]: Test: %s", SYSTEM_EMOJIS.success, data.get("delivery_id"))

            case "EVENT_CREATED" | "EVENT_ACTIVATED" | "EVENT_CANCELLED" | "EVENT_COMPLETED" | "EVENT_WINNERS_SELECTED":
                log.info("[%s]: Unhandled event type: %s", SYSTEM_EMOJIS.loading, event_type)

            case _:
                log.warning("[%s]: Unknown event_type: %s", SYSTEM_EMOJIS.warning, event_type)

    except Exception:
        log.exception("[%s]: Error | %s | %s", SYSTEM_EMOJIS.failed, event_type, delivery_id)

    return web.Response(status=200)


async def _handle_vote_created(bot: "Tether", data: dict, occurred_at: str | None) -> None:
    if data.get("vote_type") == "WEBHOOK_TEST":
        return

    user_id_raw = data.get("user_platform_id")
    is_test = data.get("is_test", False)
    streak = data.get("streak_current")
    expires_at = data.get("vote_expires_at")
    project_id = data.get("project_platform_id")

    try:
        user_id = int(user_id_raw)
    except (TypeError, ValueError):
        log.warning("[%s]: User: %s", SYSTEM_EMOJIS.warning, user_id_raw)
        return

    await apply_webhook_vote(
        bot,
        user_id=user_id,
        occurred_at=occurred_at,
        project_id=project_id,
        expires_at=expires_at,
        streak=streak,
        is_test=is_test,
    )


@web.middleware
async def cors_middleware(request: web.Request, handler) -> web.Response:
    log.info("[%s]: %s %s", SYSTEM_EMOJIS.loading, request.method, request.path)
    if request.method == "OPTIONS":
        response = web.Response(status=200)
    else:
        response = await handler(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, ngrok-skip-browser-warning"
    return response


_DEFAULT_PERMS = {"send_messages", "view_channel", "embed_links"}


def _get_command_permissions(command) -> list[str]:
    perms = getattr(command.callback, "__tether_permissions__", None)
    if not perms:
        return []
    return [
        n.replace("_", " ").title()
        for n, r in perms.get("author", {}).items()
        if r and n not in _DEFAULT_PERMS
    ]


def _serialize_command(command, category: str) -> dict:
    subs = []
    if hasattr(command, "commands"):
        subs = sorted(c.name for c in command.commands)

    return {
        "name": command.qualified_name,
        "description": command.description or command.help or "",
        "category": category,
        "subcommands": subs,
        "permissions": _get_command_permissions(command),
    }


async def commands_list(request: web.Request) -> web.Response:
    bot = request.app["bot"]
    result: list[dict] = []
    seen: set[str] = set()

    for command in bot.walk_commands():
        if command.hidden:
            continue
        if command.parent is not None:
            continue
        if command.cog is None:
            continue

        module = command.cog.__module__
        parts = module.split(".")
        category = parts[2].lower() if len(parts) >= 3 else "other"

        if category == "developer":
            continue

        name = command.qualified_name
        if name in seen:
            continue
        seen.add(name)

        result.append(_serialize_command(command, category))

    result.sort(key=lambda c: (c["category"], c["name"]))
    return web.json_response(result)


async def start_web_server(bot) -> None:
    app = web.Application(middlewares=[cors_middleware])
    app["bot"] = bot

    app.router.add_get("/", health)
    app.router.add_get("/stats", stats)
    app.router.add_get("/updatelog", updatelog)
    app.router.add_get("/commands", commands_list)
    app.router.add_get("/favicon.ico", favicon)
    app.router.add_post("/vote", votetracker_webhook)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", WEB_PORT)
    await site.start()

    bot.web_app = app

    log.info("[%s]: Web Server | %s", SYSTEM_EMOJIS.success, VOTE_AUTH_MODE)
