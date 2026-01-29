import logging
from pathlib import Path

import discord
from discord.ext import commands

from src.config.env import PREFIX
from src.constants.emojis import SYSTEM_EMOJIS

log = logging.getLogger(__name__)


class Tether(commands.AutoShardedBot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.presences = False

        super().__init__(
            command_prefix=PREFIX,
            intents=intents,
            help_command=None,
        )

    async def setup_hook(self) -> None:
        await self._load_cogs()

    async def _load_cogs(self) -> None:
        src_root = Path(__file__).parents[1]
        cogs_root = src_root / "cogs"

        for file in cogs_root.rglob("*.py"):
            if file.name.startswith("_"):
                continue

            relative = file.relative_to(src_root)
            module = "src." + ".".join(relative.with_suffix("").parts)

            try:
                await self.load_extension(module)
                cog_name = list(self.cogs.keys())[-1]
                log.info("[%s]: %s", SYSTEM_EMOJIS.success, cog_name)

            except Exception:
                log.exception("[%s]: %s", SYSTEM_EMOJIS.failed, module)
