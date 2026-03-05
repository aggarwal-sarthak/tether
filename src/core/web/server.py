from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
from datetime import datetime, timezone

from aiohttp import web

from src.constants.emojis import SYSTEM_EMOJIS

log = logging.getLogger(__name__)


AUTH_MODE = os.getenv("VOTE_AUTH_MODE", "AUTH_HEADER").upper()
SIGNING_SECRET = os.getenv("VOTE_TRACKER_SIGNATURE", "")
AUTH_TOKEN = os.getenv("VOTE_AUTH_HEADER", "")


def _verify_signature(request: web.Request, raw_body: bytes) -> bool:
    timestamp = request.headers.get("X-VT-Timestamp", "")
    signature = request.headers.get("X-VT-Signature", "")

    if not timestamp or not signature or not SIGNING_SECRET:
        return False

    expected = hmac.new(
        SIGNING_SECRET.encode(),
        f"{timestamp}.".encode() + raw_body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected, signature)


def _verify_auth_header(request: web.Request) -> bool:
    if not AUTH_TOKEN:
        return False

    return request.headers.get("Authorization") == f"Bearer {AUTH_TOKEN}"


def _auth_ok(request: web.Request, raw_body: bytes) -> bool:
    if AUTH_MODE == "SIGNATURE":
        return _verify_signature(request, raw_body)
    return _verify_auth_header(request)


async def health(_: web.Request) -> web.Response:
    return web.Response(text="Tether OK!")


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

    user_id_raw = data.get("user_platform_id")
    if event_type == "VOTE_CREATED" and user_id_raw and occurred_at:
        delivery_id = f"{user_id_raw}:{occurred_at}"
    else:
        delivery_id = request.headers.get("X-VT-Delivery-Id", "")

    log.info(f"[{SYSTEM_EMOJIS.loading}]: Webhook | {event_type} | {delivery_id} | {attempt}")

    bot = request.app["bot"]
    users = bot.mongo.collection("users")

    if delivery_id:
        webhooks = bot.mongo.collection("processed_webhooks")
        try:
            existing = await webhooks.find_one({"delivery_id": delivery_id})
            if existing:
                return web.Response(status=200)

            await webhooks.insert_one(
                {
                    "delivery_id": delivery_id,
                    "event_type": event_type,
                    "processed_at": datetime.now(tz=timezone.utc),
                }
            )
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
    weight = data.get("weight", 1)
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
                "vote_count": 0 if is_test else weight,
            },
            "$setOnInsert": {
                "first_vote_at": occurred_at or now.isoformat(),
            },
        },
        upsert=True,
    )


async def start_web_server(bot) -> None:
    port = int(os.getenv("PORT", 8080))

    app = web.Application()
    app["bot"] = bot

    app.router.add_get("/", health)
    app.router.add_post("/vote", votetracker_webhook)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    bot.web_app = app

    log.info(f"[{SYSTEM_EMOJIS.success}]: Web Server | {AUTH_MODE}")
