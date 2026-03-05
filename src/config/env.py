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
PREFIX: str = os.getenv("PREFIX", "!")
OWNER_IDS: list[int] = [int(x.strip()) for x in require_env("OWNER_IDS").split(",")]
MONGO_URI: str = os.getenv("MONGO_URI")
RAPID_TOKEN: str = os.getenv("RAPID_TOKEN")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY")
HENRIK_API_KEY: str = os.getenv("HENRIK_API_KEY")
TOPGG_TOKEN: str = os.getenv("TOPGG_TOKEN")
BOT_USER_ID: int = int(os.getenv("BOT_USER_ID"))
VOTE_TRACKER_API: str = os.getenv("VOTE_TRACKER_API")
GUILD_COLLECTION: str = "guilds"
DB_NAME: str = "tether"

INVITE_URL: str = "https://discord.com/oauth2/authorize?client_id=756052319417925633&scope=bot&permissions=2147483656&redirect_uri=https%3A%2F%2Fdiscord.gg%2F5UqVvZj"
SUPPORT_SERVER_URL: str = "https://discord.gg/5UqVvZj"
VOTE_URL: str = "https://top.gg/bot/756052319417925633/vote"
