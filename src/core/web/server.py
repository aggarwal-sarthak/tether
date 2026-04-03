from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from datetime import datetime, timezone

import aiohttp
from aiohttp import web

from src.config.env import VOTE_AUTH_HEADER, VOTE_AUTH_MODE, VOTE_TRACKER_SIGNATURE, WEB_PORT
from src.constants.emojis import SYSTEM_EMOJIS

log = logging.getLogger(__name__)


def _verify_signature(request: web.Request, raw_body: bytes) -> bool:
    timestamp = request.headers.get("X-VT-Timestamp", "")
    signature = request.headers.get("X-VT-Signature", "")

    if not timestamp or not signature or not VOTE_TRACKER_SIGNATURE:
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


async def stats(request: web.Request) -> web.Response:
    bot = request.app["bot"]

    guild_count = len(bot.guilds)
    member_count = sum(g.member_count or 0 for g in bot.guilds)
    latency_ms = round(bot.latency * 1000)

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
            "latency_ms": latency_ms,
            "uptime": uptime,
            "avatar_url": avatar_url,
        }
    )


async def favicon(request: web.Request) -> web.Response:
    bot = request.app["bot"]
    if not bot.user:
        return web.Response(status=404)
    url = str(bot.user.display_avatar.url)
    async with aiohttp.ClientSession() as session, session.get(url) as resp:
        data = await resp.read()
        content_type = resp.headers.get("Content-Type", "image/png")
        return web.Response(body=data, content_type=content_type)


async def votetracker_webhook(request: web.Request) -> web.Response:
    raw_body = await request.read()

    if not _auth_ok(request, raw_body):
        log.warning(f"[{SYSTEM_EMOJIS.failed}]: Auth Failed: {request.headers.get('X-VT-Delivery-Id', '?')}")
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

    log.info(f"[{SYSTEM_EMOJIS.loading}]: Webhook | {event_type} | {delivery_id} | {attempt}")

    bot = request.app["bot"]
    users = bot.mongo.collection("users")

    if delivery_id:
        webhooks = bot.mongo.collection("processed_webhooks")
        try:
            result = await webhooks.update_one(
                {"_id": delivery_id},
                {
                    "$setOnInsert": {
                        "event_type": event_type,
                        "processed_at": datetime.now(tz=timezone.utc),
                    }
                },
                upsert=True,
            )
            if not result.upserted_id:
                return web.Response(status=200)
        except Exception:
            log.exception(f"[{SYSTEM_EMOJIS.failed}]: Failed: {delivery_id}")

    try:
        match event_type:
            case "VOTE_CREATED":
                await _handle_vote_created(users, data, occurred_at)

            case "WEBHOOK_TEST":
                log.info(f"[{SYSTEM_EMOJIS.failed}]: Test: {data.get('delivery_id')}")

            case "EVENT_CREATED" | "EVENT_ACTIVATED" | "EVENT_CANCELLED" | "EVENT_COMPLETED" | "EVENT_WINNERS_SELECTED":
                log.info(f"[{SYSTEM_EMOJIS.failed}]: Unhandled event type: {event_type}")

            case _:
                log.warning(f"[{SYSTEM_EMOJIS.warning}]: Unknown event_type: {event_type}")

    except Exception:
        log.exception(f"[{SYSTEM_EMOJIS.failed}]: Error | {event_type} | {delivery_id}")

    return web.Response(status=200)


async def _handle_vote_created(users, data: dict, occurred_at: str | None) -> None:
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
        log.warning(f"[{SYSTEM_EMOJIS.warning}]: User: {user_id_raw}")
        return

    now = datetime.now(tz=timezone.utc)

    await users.update_one(
        {"_id": user_id},
        {
            "$set": {
                "last_vote_at": occurred_at or now.isoformat(),
                "last_vote_project": project_id,
                "last_vote_expires": expires_at,
                "vote_streak": streak,
            },
            "$inc": {
                "vote_count": 0 if is_test else 1,
            },
            "$setOnInsert": {
                "first_vote_at": occurred_at or now.isoformat(),
            },
        },
        upsert=True,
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


async def start_web_server(bot) -> None:
    app = web.Application(middlewares=[cors_middleware])
    app["bot"] = bot

    app.router.add_get("/", health)
    app.router.add_get("/stats", stats)
    app.router.add_get("/favicon.ico", favicon)
    app.router.add_post("/vote", votetracker_webhook)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", WEB_PORT)
    await site.start()

    bot.web_app = app

    log.info(f"[{SYSTEM_EMOJIS.success}]: Web Server | {VOTE_AUTH_MODE}")
