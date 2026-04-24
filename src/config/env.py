import os

from dotenv import load_dotenv

load_dotenv()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None:
        msg = f"[ERROR]: Missing Env Variable: {name}"
        raise RuntimeError(msg)
    return value


TOKEN: str = require_env("TOKEN")
PREFIX: str = os.getenv("PREFIX", ";")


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


OWNER_IDS: list[int] = _parse_owner_ids(require_env("OWNER_IDS"))
MONGO_URI: str = require_env("MONGO_URI")
RAPID_TOKEN: str | None = os.getenv("RAPID_TOKEN")
GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
HENRIK_API_KEY: str | None = os.getenv("HENRIK_API_KEY")
TOPGG_TOKEN: str | None = os.getenv("TOPGG_TOKEN")
BOT_USER_ID: int = int(require_env("BOT_USER_ID"))
VOTE_TRACKER_API: str | None = os.getenv("VOTE_TRACKER_API")
VOTE_TRACKER_INTEGRATION_ID: str = os.getenv("VOTE_TRACKER_INTEGRATION_ID", "")

# Database collection names
DB_NAME: str = "tether"
AFK_COLLECTION: str = "afks"
GUILD_COLLECTION: str = "guilds"
PROCESSED_WEBHOOK_COLLECTION: str = "processed_webhooks"
REMINDER_COLLECTION: str = "reminders"
USER_COLLECTION: str = "users"
REDEEMABLE_COLLECTION: str = "redeemables"

# Bot URLs
INVITE_URL: str = "https://discord.com/oauth2/authorize?client_id=756052319417925633&permissions=8&redirect_uri=https%3A%2F%2Fdiscord.gg%2F5UqVvZj&integration_type=0&scope=bot+applications.commands"
SUPPORT_SERVER_URL: str = "https://discord.gg/5UqVvZj"
VOTE_URL: str = "https://top.gg/bot/756052319417925633/vote"

# Log channel IDs - set these in .env
JOIN_LOG_CHANNEL: int = int(os.getenv("JOIN_LOG_CHANNEL", "0"))
LEAVE_LOG_CHANNEL: int = int(os.getenv("LEAVE_LOG_CHANNEL", "0"))
ERROR_LOG_CHANNEL: int = int(os.getenv("ERROR_LOG_CHANNEL", "0"))
UPDATE_LOG_CHANNEL: int = int(os.getenv("UPDATE_LOG_CHANNEL", "0"))
BOT_LOG_CHANNEL: int = int(os.getenv("BOT_LOG_CHANNEL", "0"))
DM_LOG_CHANNEL: int = int(os.getenv("DM_LOG_CHANNEL", "0"))

# Web server config
WEB_PORT: int = int(os.getenv("PORT", "8080"))
VOTE_AUTH_MODE: str = os.getenv("VOTE_AUTH_MODE", "AUTH_HEADER").upper()
if VOTE_AUTH_MODE not in {"SIGNATURE", "AUTH_HEADER"}:
    raise RuntimeError(f"[ERROR]: Invalid VOTE_AUTH_MODE: {VOTE_AUTH_MODE!r}. Must be SIGNATURE or AUTH_HEADER")
VOTE_TRACKER_SIGNATURE: str = os.getenv("VOTE_TRACKER_SIGNATURE", "")
VOTE_AUTH_HEADER: str = os.getenv("VOTE_AUTH_HEADER", "")
NGROK_AUTH_TOKEN: str = os.getenv("NGROK_AUTH_TOKEN", "")
