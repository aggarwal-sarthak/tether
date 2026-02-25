import discord
from discord.ext import commands

from src.config.env import GUILD_COLLECTION
from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

_STICKY_PREVIEW_LEN = 40


def _status_emoji(collection: dict | list) -> str:
    return MESSAGE_EMOJIS.success if collection else MESSAGE_EMOJIS.failed


def _format_aliases(aliases: dict) -> str:
    if not aliases:
        return ""
    return "\n".join(f"{MESSAGE_EMOJIS.success} `{alias}` : `{target}`" for alias, target in aliases.items())


def _format_disabled(disabled: list) -> str:
    if not disabled:
        return ""
    return ", ".join(f"`{name}`" for name in disabled)


def _format_stickies(stickies: dict, guild: discord.Guild) -> str:
    if not stickies:
        return ""
    lines = []
    for channel_id, data in stickies.items():
        channel = guild.get_channel(int(channel_id))
        ref = channel.mention if channel else f"`#{channel_id}`"
        status = MESSAGE_EMOJIS.success if data.get("is_active", True) else MESSAGE_EMOJIS.failed
        preview = data.get("content", "")
        if len(preview) > _STICKY_PREVIEW_LEN:
            preview = preview[:_STICKY_PREVIEW_LEN] + "…"
        lines.append(f"{status} {ref}\n`{preview}`")
    return "\n".join(lines)


def _format_autonick(configs: list) -> str:
    if not configs:
        return ""
    lines = []
    for rule in configs:
        rule_id = rule.get("id", "?")[:6]
        target = rule.get("target", "user")
        trigger = rule.get("trigger", "join")
        parts = []
        if rule.get("prefix"):
            parts.append(f"\nPrefix : `{rule['prefix']}`")
        if rule.get("suffix"):
            parts.append(f"\nSuffix : `{rule['suffix']}`")
        desc = ", ".join(parts) if parts else "no affix"
        lines.append(f"{MESSAGE_EMOJIS.success} `{rule_id}` : `{target.upper()}` on `{trigger.upper()}` {desc}")
    return "\n".join(lines)


def _format_slowmode(channel_ids: list, guild: discord.Guild) -> str:
    if not channel_ids:
        return ""
    lines = []
    for channel_id in channel_ids:
        channel = guild.get_channel(int(channel_id))
        lines.append(f"{MESSAGE_EMOJIS.success} {channel.mention if channel else f'`#{channel_id}`'}")
    return "\n".join(lines)


class Settings(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="settings",
        aliases=["config"],
        description="View this server's bot configuration",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 10)
    async def settings(self, ctx: commands.Context) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        if ctx.guild is None:
            return

        col = self.bot.mongo.collection(GUILD_COLLECTION)
        doc = await col.find_one({"_id": ctx.guild.id}) or {}

        aliases = doc.get("aliases", {})
        disabled_commands = doc.get("disabled_commands", [])
        stickies = doc.get("stickies", {})
        autonick_configs = doc.get("autonick", {}).get("configs", [])
        auto_slowmode = doc.get("slowmode", {}).get("auto_channels", [])

        embed = request_embed(
            ctx=ctx,
            title="Server Settings",
            description="Current bot configuration for this server.",
        )
        embed.add_field(
            name="Prefix",
            value=f"`{doc.get('prefix', self.bot.default_prefix)}`",
            inline=True,
        )
        embed.add_field(
            name=f"Aliases ({len(aliases)})",
            value=_format_aliases(aliases),
            inline=False,
        )
        embed.add_field(
            name=f"Disabled Commands ({len(disabled_commands)})",
            value=_format_disabled(disabled_commands),
            inline=False,
        )
        embed.add_field(
            name=f"Sticky Messages ({len(stickies)}/5)",
            value=_format_stickies(stickies, ctx.guild),
            inline=False,
        )
        embed.add_field(
            name=f"Autonick Rules ({len(autonick_configs)}/5)",
            value=_format_autonick(autonick_configs),
            inline=False,
        )
        embed.add_field(
            name=f"Auto-Slowmode ({len(auto_slowmode)}/5)",
            value=_format_slowmode(auto_slowmode, ctx.guild),
            inline=False,
        )

        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Settings(bot))
