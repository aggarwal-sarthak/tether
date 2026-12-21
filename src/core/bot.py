from __future__ import annotations

import asyncio
import contextlib
import logging
import platform
import shutil
import subprocess
from pathlib import Path

import aiohttp
import aiohttp.web
import discord
from discord.ext import commands, tasks
from pyngrok import ngrok
from pyngrok.exception import PyngrokNgrokError, PyngrokNgrokHTTPError

from src.config.env import (
    DB_NAME,
    GUILD_COLLECTION,
    MONGO_URI,
    NGROK_AUTH_TOKEN,
    NGROK_DOMAIN,
    OWNER_IDS,
    PREFIX,
    VOTE_TRACKER_INTEGRATION_ID,
    WEB_PORT,
)
from src.constants.channels import LOG_CHANNELS
from src.constants.emojis import SYSTEM_EMOJIS
from src.core.checks.command import guild_command_gate
from src.core.listings.registry import ListingRegistry, build_registry
from src.core.mongo import Mongo
from src.core.services.henrik import HenrikClient
from src.core.services.rengar import RengarClient
from src.core.services.valorant import ValorantAPIClient
from src.core.services.votetracker import VoteTrackerClient
from src.core.storage.alias import get_guild_aliases
from src.core.storage.commands import GuildCommandSettings
from src.core.storage.guilds import iter_prefix_alias_documents
from src.core.storage.prefix import get_guild_prefix
from src.core.storage.audit import ensure_audit_indexes, purge_guild_audit
from src.core.storage.users import ensure_user_indexes, load_noprefix_users
from src.core.utils.text import chunk_text
from src.core.views.updatelog import maybe_send_updatelog_notification
from src.core.web.server import start_web_server

log = logging.getLogger(__name__)


async def resolve_prefix(bot: Tether, message: discord.Message) -> list[str]:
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
    henrik: HenrikClient
    rengar: RengarClient
    valorant_api: ValorantAPIClient
    votetracker: VoteTrackerClient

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
            guild_messages=True,
            dm_messages=True,
            guild_reactions=True,
            dm_reactions=False,
            guild_typing=False,
            dm_typing=True,
            message_content=False,
            guild_scheduled_events=False,
            auto_moderation_configuration=False,
            auto_moderation_execution=False,
        )

        self.default_prefix = PREFIX
        self.mongo = Mongo(uri=MONGO_URI, database=DB_NAME)
        self.global_noprefix_users: set[int] = set()

        self.prefix_cache: dict[int, str] = {}
        self.alias_cache: dict[int, dict[str, str]] = {}
        self.web_app: aiohttp.web.Application | None = None
        self.listings: ListingRegistry = build_registry()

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
        await ensure_user_indexes(self)
        await ensure_audit_indexes(self)
        await self.refresh_global_noprefix_users()
        await self._warm_cache()
        await self._load_cogs()

        try:
            await start_web_server(self)
        except Exception:
            log.exception("[%s]: Web server failed to start", SYSTEM_EMOJIS.failed)

        await self._start_tunnel()

    async def _start_tunnel(self) -> None:
        try:
            if platform.system() == "Windows":
                taskkill = shutil.which("taskkill")
                if taskkill:
                    with contextlib.suppress(Exception):
                        await asyncio.get_running_loop().run_in_executor(
                            None,
                            lambda: subprocess.run(
                                [taskkill, "/F", "/IM", "ngrok.exe"],
                                capture_output=True,
                                check=False,
                            ),
                        )

            if NGROK_AUTH_TOKEN:
                try:
                    ngrok.set_auth_token(NGROK_AUTH_TOKEN)
                except PyngrokNgrokError as exc:
                    if "already set" not in str(exc):
                        raise

            await asyncio.get_running_loop().run_in_executor(None, ngrok.kill)

            try:
                connect_kwargs = {"domain": NGROK_DOMAIN} if NGROK_DOMAIN else {}
                tunnel = await asyncio.get_running_loop().run_in_executor(
                    None,
                    lambda: ngrok.connect(WEB_PORT, "http", **connect_kwargs),
                )
                log.info(
                    "[%s]: Tunnel URL: %s", SYSTEM_EMOJIS.success, tunnel.public_url
                )
            except PyngrokNgrokHTTPError as exc:
                if "ERR_NGROK_334" in str(exc):
                    tunnels = ngrok.get_tunnels()
                    url = tunnels[0].public_url if tunnels else "already online"
                    log.warning(
                        "[%s]: Tunnel already online: %s", SYSTEM_EMOJIS.warning, url
                    )
                else:
                    raise
        except ImportError:
            log.warning(
                "[%s]: pyngrok not installed, tunnel not started", SYSTEM_EMOJIS.warning
            )
        except Exception:
            log.exception("[%s]: Tunnel failed to start", SYSTEM_EMOJIS.failed)

    async def _warm_cache(self) -> None:
        try:
            async for doc in iter_prefix_alias_documents(self):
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
        self.prefix_cache.pop(guild_id, None)

    def invalidate_aliases(self, guild_id: int) -> None:
        self.alias_cache.pop(guild_id, None)

    async def post_listing_stats(self) -> None:
        await self.listings.post_stats(self)

    async def on_guild_join(self, guild: discord.Guild) -> None:
        await self.post_listing_stats()

    async def on_guild_remove(self, guild: discord.Guild) -> None:
        self.prefix_cache.pop(guild.id, None)
        self.alias_cache.pop(guild.id, None)
        await self.mongo.collection(GUILD_COLLECTION).delete_one({"_id": guild.id})
        await purge_guild_audit(self, guild.id)
        await self.post_listing_stats()

    async def refresh_global_noprefix_users(self) -> None:
        self.global_noprefix_users.clear()
        self.global_noprefix_users.update(await load_noprefix_users(self))

    async def set_activity(self) -> None:
        await self.change_presence(
            status=discord.Status.online,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=(
                    f"{len(self.guilds)} servers | {sum(g.member_count or 0 for g in self.guilds)} members"
                ),
            ),
        )

    @tasks.loop(minutes=5)
    async def _refresh_status(self) -> None:
        await self.set_activity()
        await self.listings.heartbeat(self)

    async def _log_dm(self, message: discord.Message) -> None:
        channel = self.get_channel(LOG_CHANNELS.DM_LOGS)
        if not isinstance(channel, discord.abc.Messageable):
            return

        parts = [
            "DM received",
            f"User: `{message.author}` (`{message.author.id}`)",
            f"Timestamp: `{message.created_at.isoformat()}`",
        ]

        if message.content:
            parts.append(f"Content: `{message.content}`")

        if message.attachments:
            attachments = [
                f"{a.filename} ({a.size} bytes) {a.url}" for a in message.attachments
            ]
            parts.append("Attachments:\n" + "\n".join(attachments))

        if message.stickers:
            stickers = [f"{s.name} ({s.id})" for s in message.stickers]
            parts.append("Stickers:\n" + "\n".join(stickers))

        if message.embeds:
            parts.append(f"Embeds: `{len(message.embeds)}`")

        content = "\n".join(parts)
        for chunk in chunk_text(content, size=2000):
            with contextlib.suppress(discord.HTTPException):
                await channel.send(content=chunk)

    async def _process_dm_commands(self, message: discord.Message) -> None:
        ctx = await self.get_context(message)

        if ctx.command is None:
            return

        if ctx.command.qualified_name != "help":
            return

        await self.invoke(ctx)

    async def on_ready(self) -> None:
        await self.set_activity()
        if not self._refresh_status.is_running():
            self._refresh_status.start()
        await self.post_listing_stats()
        await self.listings.update_pages(self)

        if self.user:
            log.info(
                "[%s]: Bot ready as %s (ID: %s)",
                SYSTEM_EMOJIS.success,
                self.user.name,
                self.user.id,
            )

    async def close(self) -> None:
        await super().close()
        if hasattr(self, "henrik"):
            await self.henrik.close()
        if hasattr(self, "rengar"):
            await self.rengar.close()
        if hasattr(self, "valorant_api"):
            await self.valorant_api.close()
        if hasattr(self, "votetracker"):
            await self.votetracker.close()
        if hasattr(self, "listings"):
            await self.listings.close()
        if hasattr(self, "mongo"):
            await self.mongo.close()

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        if message.guild is None and message.author.id not in OWNER_IDS:
            await asyncio.gather(
                self._log_dm(message),
                self._process_dm_commands(message),
                return_exceptions=True,
            )
            return

        await self._try_alias(message)
        await self.process_commands(message)

    async def _try_alias(self, message: discord.Message) -> None:
        if message.guild is None:
            return

        prefixes = await self.get_prefix(message)
        if isinstance(prefixes, str):
            prefixes = [prefixes]

        used_prefix = next(
            (p for p in prefixes if p and message.content.startswith(p)),
            None,
        )

        if used_prefix is None:
            return

        content = message.content[len(used_prefix) :].strip()
        if not content:
            return

        invoked, *rest = content.split(maxsplit=1)

        guild_id = message.guild.id

        if guild_id not in self.alias_cache:
            aliases = await get_guild_aliases(self, guild_id)
            self.alias_cache[guild_id] = aliases

        target = self.alias_cache[guild_id].get(invoked.lower())
        if not target:
            return

        new_content = f"{used_prefix}{target}"
        if rest:
            new_content = f"{new_content} {rest[0]}"

        message.content = new_content

    async def _load_cogs(self) -> None:
        src_root = Path(__file__).parents[1]
        cogs_root = src_root / "cogs"

        for file in sorted(cogs_root.rglob("*.py")):
            if file.name.startswith("_"):
                continue

            relative = file.relative_to(src_root)
            module = "src." + ".".join(relative.with_suffix("").parts)

            try:
                await self.load_extension(module)
                log.info("[%s]: %s", SYSTEM_EMOJIS.success, module)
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
        if not isinstance(channel, discord.abc.Messageable):
            return

        channel_name = getattr(ctx.channel, "name", "DM")
        raw_content = ctx.message.content[:500].replace("`", "ˋ")
        with contextlib.suppress(discord.HTTPException):
            await channel.send(
                content=(
                    "Command used\n"
                    f"User: `{ctx.author}` (`{ctx.author.id}`)\n"
                    f"Guild: `{ctx.guild.name}` (`{ctx.guild.id}`)\n"
                    f"Channel: `{channel_name}` (`{ctx.channel.id}`)\n"
                    f"Command: `{ctx.command.qualified_name}`\n"
                    f"Content: `{raw_content}`"
                ),
            )

        member = ctx.author
        if not isinstance(member, discord.Member):
            return

        perms = member.guild_permissions
        is_owner = ctx.guild.owner_id == member.id
        if not (is_owner or perms.manage_guild or perms.administrator):
            return

        if not isinstance(ctx.channel, discord.abc.Messageable):
            return

        with contextlib.suppress(Exception):
            await maybe_send_updatelog_notification(
                self,
                ctx.message,
                channel=ctx.channel,
                user_id=ctx.author.id,
                guild_id=ctx.guild.id,
                interaction=ctx.interaction,
            )
