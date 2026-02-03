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
GUILD_COLLECTION: str = "guilds"
DB_NAME: str = "tether"
