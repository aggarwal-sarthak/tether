from __future__ import annotations

import asyncio
import contextlib
import logging
from pathlib import Path

import aiohttp
import discord
from discord.ext import commands

from src.config.env import (
    BOT_USER_ID,
    DB_NAME,
    GUILD_COLLECTION,
    MONGO_URI,
    NGROK_AUTH_TOKEN,
    OWNER_IDS,
    PREFIX,
    TOPGG_TOKEN,
    VOTE_TRACKER_INTEGRATION_ID,
    WEB_PORT,
)
from src.constants.channels import LOG_CHANNELS
from src.constants.emojis import SYSTEM_EMOJIS
from src.core.checks.command import guild_command_gate
from src.core.mongo import Mongo
from src.core.services.henrik import HenrikClient
from src.core.services.rengar import RengarClient
from src.core.services.valorant import ValorantAPIClient
from src.core.services.votetracker import VoteTrackerClient
from src.core.storage.commands import GuildCommandSettings
from src.core.storage.prefix import get_guild_prefix
from src.core.web.server import start_web_server

log = logging.getLogger(__name__)


async def resolve_prefix(bot: Tether, message: discord.Message):
    if not message.guild:
        return commands.when_mentioned_or(bot.default_prefix)(bot, message)

    guild_id = message.guild.id

    if guild_id not in bot.prefix_cache:
        prefix = await get_guild_prefix(bot, guild_id) or bot.default_prefix
        bot.prefix_cache[guild_id] = prefix

    prefix = bot.prefix_cache[guild_id]
    base_prefixes = commands.when_mentioned_or(prefix)(bot, message)

    if message.author.id in bot.global_noprefix_users and "" not in base_prefixes:
        return [*base_prefixes, ""]

    return base_prefixes


class Tether(commands.AutoShardedBot):
    def __init__(self) -> None:
        intents = discord.Intents(
            guilds=True,
            members=True,
            moderation=True,
            emojis_and_stickers=True,
            integrations=False,
            webhooks=False,
            invites=True,
            voice_states=True,
            # presences=True,
            guild_messages=True,
            dm_messages=True,
            guild_reactions=True,
            dm_reactions=False,
            guild_typing=False,
            dm_typing=True,
            message_content=True,
            guild_scheduled_events=False,
            auto_moderation_configuration=False,
            auto_moderation_execution=False,
        )

        self.default_prefix = PREFIX
        self.mongo = Mongo(uri=MONGO_URI, database=DB_NAME)
        self.global_noprefix_users: set[int] = set()

        self.prefix_cache: dict[int, str] = {}
        self.alias_cache: dict[int, dict[str, str]] = {}

        super().__init__(
            command_prefix=resolve_prefix,
            intents=intents,
            help_command=None,
            owner_ids=set(OWNER_IDS),
            case_insensitive=True,
        )

        self.guild_commands = GuildCommandSettings(
            self.mongo.collection(GUILD_COLLECTION),
        )

    async def setup_hook(self) -> None:
        self.henrik = HenrikClient()
        self.rengar = RengarClient()
        self.valorant_api = ValorantAPIClient()
        self.votetracker = VoteTrackerClient(integration_id=VOTE_TRACKER_INTEGRATION_ID)

        self.add_check(guild_command_gate)
        await self._load_global_noprefix()
        await self._warm_cache()
        await self._load_cogs()

        try:
            await start_web_server(self)
        except Exception:
            log.exception("[%s]: Web server failed to start", SYSTEM_EMOJIS.failed)

        await self._start_tunnel()

    async def _start_tunnel(self) -> None:
        try:
            from pyngrok import ngrok  # type: ignore[import]

            if NGROK_AUTH_TOKEN:
                ngrok.set_auth_token(NGROK_AUTH_TOKEN)

            tunnel = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: ngrok.connect(WEB_PORT, "http"),
            )
            log.info("[%s]: Tunnel URL: %s", SYSTEM_EMOJIS.success, tunnel.public_url)
        except ImportError:
            log.warning("[%s]: pyngrok not installed, tunnel not started", SYSTEM_EMOJIS.warning)
        except Exception:
            log.exception("[%s]: Tunnel failed to start", SYSTEM_EMOJIS.failed)

    async def _warm_cache(self) -> None:
        try:
            async for doc in self.mongo.collection("guilds").find(
                {},
                {"_id": 1, "prefix": 1, "aliases": 1},
            ):
                guild_id = doc["_id"]
                if "prefix" in doc:
                    self.prefix_cache[guild_id] = doc["prefix"]
                if isinstance(doc.get("aliases"), dict):
                    self.alias_cache[guild_id] = doc["aliases"]

            log.info(
                "[%s]: Cache warmed - %d prefixes, %d alias maps",
                SYSTEM_EMOJIS.success,
                len(self.prefix_cache),
                len(self.alias_cache),
            )
        except Exception:
            log.exception("[%s]: Failed to warm cache", SYSTEM_EMOJIS.failed)

    def invalidate_prefix(self, guild_id: int) -> None:
        """Call this after updating a guild's prefix so the cache stays fresh."""
        self.prefix_cache.pop(guild_id, None)

    def invalidate_aliases(self, guild_id: int) -> None:
        """Call this after updating a guild's aliases so the cache stays fresh."""
        self.alias_cache.pop(guild_id, None)

    async def post_topgg_stats(self) -> None:
        if not self.user:
            return

        if self.user.id != BOT_USER_ID:
            return

        url = f"https://top.gg/api/bots/{self.user.id}/stats"

        payload = {
            "server_count": len(self.guilds),
            "shard_count": self.shard_count,
        }

        headers = {
            "Authorization": TOPGG_TOKEN,
            "Content-Type": "application/json",
        }

        try:
            async with aiohttp.ClientSession() as session, session.post(url, json=payload, headers=headers) as resp:
                if resp.status != 200:
                    log.error("[%s]: Top.gg post failed: %s", SYSTEM_EMOJIS.failed, await resp.text())
                else:
                    log.info("[%s]: Top.gg stats posted successfully", SYSTEM_EMOJIS.success)
        except aiohttp.ClientError as exc:
            log.exception("Top.gg request error: %s", exc)

    async def on_guild_join(self, guild: discord.Guild) -> None:
        await self.post_topgg_stats()

    async def on_guild_remove(self, guild: discord.Guild) -> None:
        self.prefix_cache.pop(guild.id, None)
        self.alias_cache.pop(guild.id, None)
        await self.post_topgg_stats()

    async def _load_global_noprefix(self) -> None:
        collection = self.mongo.collection("users")

        async for doc in collection.find({}, {"_id": 1}):
            user_id = doc.get("_id")
            if isinstance(user_id, int):
                self.global_noprefix_users.add(user_id)

    async def set_activity(self) -> None:
        await self.change_presence(
            status=discord.Status.online,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=(f"{len(self.guilds)} servers | {sum(g.member_count or 0 for g in self.guilds)} members"),
            ),
        )

    async def _log_dm(self, message: discord.Message) -> None:
        channel = self.get_channel(LOG_CHANNELS.DM_LOGS)
        if channel is None:
            return

        parts = [
            "DM received",
            f"User: `{message.author}` (`{message.author.id}`)",
            f"Timestamp: `{message.created_at.isoformat()}`",
        ]

        if message.content:
            parts.append(f"Content: `{message.content}`")

        if message.attachments:
            attachments = [f"{a.filename} ({a.size} bytes) {a.url}" for a in message.attachments]
            parts.append("Attachments:\n" + "\n".join(attachments))

        if message.stickers:
            stickers = [f"{s.name} ({s.id})" for s in message.stickers]
            parts.append("Stickers:\n" + "\n".join(stickers))

        if message.embeds:
            parts.append(f"Embeds: `{len(message.embeds)}`")

        with contextlib.suppress(discord.HTTPException):
            await channel.send(content="\n".join(parts))

    async def _process_dm_commands(self, message: discord.Message) -> None:
        ctx = await self.get_context(message)

        if ctx.command is None:
            return

        if ctx.command.qualified_name != "help":
            return

        await self.invoke(ctx)

    async def on_ready(self) -> None:
        await self.set_activity()
        await self.post_topgg_stats()

        log.info(
            "[%s]: Bot ready as %s%s (ID: %s)",
            SYSTEM_EMOJIS.success,
            self.user.name,
            self.user.discriminator,
            self.user.id,
        )

    async def close(self) -> None:
        await self.henrik.close()
        await self.rengar.close()
        await self.valorant_api.close()
        await self.mongo.close()
        await super().close()

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        if message.guild is None and message.author.id not in OWNER_IDS:
            await self._log_dm(message)
            await self._process_dm_commands(message)
            return

        await self._try_alias(message)
        await self.process_commands(message)

    async def _try_alias(self, message: discord.Message) -> bool:
        if message.guild is None:
            return False

        prefixes = await self.get_prefix(message)
        if isinstance(prefixes, str):
            prefixes = [prefixes]

        used_prefix = next(
            (p for p in prefixes if message.content.startswith(p)),
            None,
        )

        if used_prefix is None:
            return False

        content = message.content[len(used_prefix) :].strip()
        if not content:
            return False

        invoked, *rest = content.split(maxsplit=1)

        guild_id = message.guild.id

        if guild_id not in self.alias_cache:
            doc = await self.mongo.collection("guilds").find_one(
                {"_id": guild_id},
                {"aliases": 1},
            )
            aliases = doc.get("aliases") if doc else {}
            self.alias_cache[guild_id] = aliases if isinstance(aliases, dict) else {}

        target = self.alias_cache[guild_id].get(invoked.lower())
        if not target:
            return False

        new_content = f"{used_prefix}{target}"
        if rest:
            new_content = f"{new_content} {rest[0]}"

        message.content = new_content
        return True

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
            except commands.NoEntryPointError:
                log.info("[%s]: %s", SYSTEM_EMOJIS.failed, module)
            except Exception:
                log.exception("[%s]: %s", SYSTEM_EMOJIS.failed, module)

    async def on_command_completion(self, ctx: commands.Context) -> None:
        if ctx.guild is None:
            return

        if ctx.author.id in OWNER_IDS:
            return

        channel = self.get_channel(LOG_CHANNELS.BOT_LOGS)
        if channel is None:
            return

        with contextlib.suppress(discord.HTTPException):
            await channel.send(
                content=(
                    "Command used\n"
                    f"User: `{ctx.author}` (`{ctx.author.id}`)\n"
                    f"Guild: `{ctx.guild.name}` (`{ctx.guild.id}`)\n"
                    f"Channel: `{ctx.channel.name}` (`{ctx.channel.id}`)\n"
                    f"Command: `{ctx.command.qualified_name}`\n"
                    f"Content: `{ctx.message.content}`"
                ),
            )
