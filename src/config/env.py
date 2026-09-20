import os
import warnings

from dotenv import load_dotenv

load_dotenv()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None:
        msg = f"[ERROR]: Missing Env Variable: {name}"
        raise RuntimeError(msg)
    return value


DEV: bool = os.getenv("DEV", "false").lower() in {"1", "true", "yes"}

TOKEN: str = require_env("TOKEN_DEV" if DEV else "TOKEN")


def _parse_prefix() -> str:
    key = "PREFIX_DEV" if DEV else "PREFIX"
    raw = require_env(key)
    stripped = raw.strip()
    if not stripped or len(stripped) > 10:
        raise RuntimeError(
            f"[ERROR]: {key} must be 1–10 non-whitespace characters, got {raw!r}"
        )
    return stripped


PREFIX: str = _parse_prefix()


def _parse_owner_ids(raw: str) -> list[int]:
    result = []
    for token in raw.split(","):
        token = token.strip()
        if not token:
            continue
        try:
            result.append(int(token))
        except ValueError:
            msg = f"[ERROR]: OWNER_IDS contains non-integer value: {token!r}"
            raise RuntimeError(msg) from None
    if not result:
        raise RuntimeError("[ERROR]: OWNER_IDS is empty after parsing")
    return result


def _parse_int_env(name: str, default: int | None = None) -> int:
    raw = require_env(name) if default is None else os.getenv(name, str(default))
    try:
        return int(raw)
    except ValueError:
        raise RuntimeError(f"[ERROR]: {name} must be an integer, got {raw!r}") from None


OWNER_IDS: list[int] = _parse_owner_ids(require_env("OWNER_IDS"))
MONGO_URI: str = require_env("MONGO_URI")
RAPID_TOKEN: str | None = os.getenv("RAPID_TOKEN")
GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
HENRIK_API_KEY: str | None = os.getenv("HENRIK_API_KEY")

TOPGG_TOKEN: str | None = os.getenv("TOPGG_TOKEN")
DISCORDBOTLIST_TOKEN: str | None = os.getenv("DISCORDBOTLIST_TOKEN")
DISCORDBOTSGG_TOKEN: str | None = os.getenv("DISCORDBOTSGG_TOKEN")
BOTLISTME_TOKEN: str | None = os.getenv("BOTLISTME_TOKEN")
CYBRALIST_TOKEN: str | None = os.getenv("CYBRALIST_TOKEN")
STELLARBOTLIST_TOKEN: str | None = os.getenv("STELLARBOTLIST_TOKEN")
DISCORDSCOM_TOKEN: str | None = os.getenv("DISCORDSCOM_TOKEN")
DISCORDFORGEORG_TOKEN: str | None = os.getenv("DISCORDFORGEORG_TOKEN")
BOT_USER_ID: int = _parse_int_env("BOT_USER_ID")

VOTE_TRACKER_API: str | None = os.getenv("VOTE_TRACKER_API")
VOTE_TRACKER_INTEGRATION_ID: str | None = (
    os.getenv("VOTE_TRACKER_INTEGRATION_ID") or None
)

DB_NAME: str = "tether"
AFK_COLLECTION: str = "afks"
GUILD_COLLECTION: str = "guilds"
PROCESSED_WEBHOOK_COLLECTION: str = "processed_webhooks"
REMINDER_COLLECTION: str = "reminders"
USER_COLLECTION: str = "users"
REDEEMABLE_COLLECTION: str = "redeemables"
UPDATELOG_COLLECTION: str = "updatelogs"
AUDIT_COLLECTION: str = "audit"

# Audit history is an operational record, not an archive. Ninety days answers
# "who changed this recently" without growing unbounded across every server.
AUDIT_RETENTION_SECONDS: int = 90 * 24 * 3600

INVITE_URL: str = (
    "https://discord.com/oauth2/authorize?client_id=756052319417925633&permissions=8&redirect_uri=https%3A%2F%2Fdiscord.gg%2F5UqVvZj&integration_type=0&scope=bot+applications.commands"
)
SUPPORT_SERVER_URL: str = "https://discord.gg/5UqVvZj"
VOTE_URL: str = "https://top.gg/bot/756052319417925633/vote"
WEBAPP_URL: str | None = os.getenv("CORS_ORIGIN") or None

DISCORD_CLIENT_SECRET: str | None = os.getenv("DISCORD_CLIENT_SECRET") or None
SESSION_SECRET: str | None = os.getenv("SESSION_SECRET") or None

if not DISCORD_CLIENT_SECRET or not SESSION_SECRET:
    warnings.warn(
        "[CONFIG]: DISCORD_CLIENT_SECRET and/or SESSION_SECRET are unset - the web dashboard is disabled",
        RuntimeWarning,
        stacklevel=1,
    )

JOIN_LOG_CHANNEL: int = _parse_int_env("JOIN_LOG_CHANNEL", 0)
LEAVE_LOG_CHANNEL: int = _parse_int_env("LEAVE_LOG_CHANNEL", 0)
ERROR_LOG_CHANNEL: int = _parse_int_env("ERROR_LOG_CHANNEL", 0)
UPDATE_LOG_CHANNEL: int = _parse_int_env("UPDATE_LOG_CHANNEL", 0)
BOT_LOG_CHANNEL: int = _parse_int_env("BOT_LOG_CHANNEL", 0)
DM_LOG_CHANNEL: int = _parse_int_env("DM_LOG_CHANNEL", 0)

WEB_PORT: int = _parse_int_env("PORT", 8080)
VOTE_AUTH_MODE: str = os.getenv("VOTE_AUTH_MODE", "AUTH_HEADER").upper()
if VOTE_AUTH_MODE not in {"SIGNATURE", "AUTH_HEADER"}:
    raise RuntimeError(
        f"[ERROR]: Invalid VOTE_AUTH_MODE: {VOTE_AUTH_MODE!r}. Must be SIGNATURE or AUTH_HEADER"
    )
VOTE_TRACKER_SIGNATURE: str | None = os.getenv("VOTE_TRACKER_SIGNATURE") or None
VOTE_AUTH_HEADER: str | None = os.getenv("VOTE_AUTH_HEADER") or None
NGROK_AUTH_TOKEN: str = os.getenv("NGROK_AUTH_TOKEN", "")
NGROK_DOMAIN: str | None = os.getenv("NGROK_DOMAIN")

if VOTE_AUTH_MODE == "AUTH_HEADER" and not VOTE_AUTH_HEADER:
    warnings.warn(
        "[CONFIG]: VOTE_AUTH_MODE=AUTH_HEADER but VOTE_AUTH_HEADER is empty - webhook auth is disabled",
        RuntimeWarning,
        stacklevel=1,
    )
if VOTE_AUTH_MODE == "SIGNATURE" and not VOTE_TRACKER_SIGNATURE:
    warnings.warn(
        "[CONFIG]: VOTE_AUTH_MODE=SIGNATURE but VOTE_TRACKER_SIGNATURE is empty - webhook auth is disabled",
        RuntimeWarning,
        stacklevel=1,
    )
if VOTE_TRACKER_API and not VOTE_TRACKER_INTEGRATION_ID:
    warnings.warn(
        "[CONFIG]: VOTE_TRACKER_INTEGRATION_ID is empty - vote tracking will not function",
        RuntimeWarning,
        stacklevel=1,
    )
