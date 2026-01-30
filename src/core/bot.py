import logging
from pathlib import Path

import discord
from discord.ext import commands

from src.config.env import MONGO_URI, OWNER_IDS, PREFIX
from src.constants.emojis import SYSTEM_EMOJIS
from src.core.mongo import Mongo

log = logging.getLogger(__name__)


class Tether(commands.AutoShardedBot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        # intents.members = True
        intents.presences = False

        super().__init__(
            command_prefix=commands.when_mentioned_or(PREFIX),
            intents=intents,
            help_command=None,
            owner_ids=set(OWNER_IDS),
        )

        self.mongo = Mongo(
            uri=MONGO_URI,
            database="tether",
        )

    async def setup_hook(self) -> None:
        await self._load_cogs()

    async def close(self) -> None:
        await self.mongo.close()
        await super().close()

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return

        ctx = await self.get_context(message)

        if not ctx.valid:
            await self._try_alias(message)

        await self.process_commands(message)

    async def _try_alias(self, message: discord.Message) -> None:
        prefix = await self.get_prefix(message)
        if isinstance(prefix, list):
            prefix = prefix[0]

        if not message.content.startswith(prefix):
            return

        content = message.content[len(prefix) :].strip()
        if not content:
            return

        invoked, *rest = content.split(maxsplit=1)

        guilds = self.mongo.collection("guilds")
        doc = await guilds.find_one(
            {"_id": message.guild.id},
            {"aliases": 1},
        )

        aliases = doc.get("aliases") if doc else None
        if not isinstance(aliases, dict):
            return

        target = aliases.get(invoked.lower())
        if not target:
            return

        new_content = f"{prefix}{target}"
        if rest:
            new_content = f"{new_content} {rest[0]}"

        message.content = new_content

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
