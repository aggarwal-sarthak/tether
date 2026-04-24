import asyncio
import contextlib
import logging

from src.config.env import TOKEN
from src.core.bot import Tether
from src.logging.setup import setup_logging

log = logging.getLogger(__name__)


async def _run(bot: Tether, token: str) -> None:
    async with bot:
        await bot.start(token)


def main() -> None:
    setup_logging()

    bot = Tether()
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(_run(bot, TOKEN))


if __name__ == "__main__":
    main()
