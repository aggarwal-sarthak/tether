import asyncio
import logging

from src.config.env import TOKEN
from src.core.bot import Tether
from src.logging.setup import setup_logging


def main() -> None:
    setup_logging()

    bot = Tether()
    asyncio.run(bot.start(TOKEN))


if __name__ == "__main__":
    main()
