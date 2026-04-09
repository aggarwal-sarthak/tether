import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

_PERM_GROUPS: dict[str, list[str]] = {
    "General": [
        "view_channel",
        "manage_channels",
        "manage_roles",
        "manage_emojis_and_stickers",
        "manage_webhooks",
        "manage_guild",
        "view_audit_log",
        "view_guild_insights",
    ],
    "Membership": [
        "create_instant_invite",
        "change_nickname",
        "manage_nicknames",
        "kick_members",
        "ban_members",
        "moderate_members",
    ],
    "Text": [
        "send_messages",
        "send_messages_in_threads",
        "create_public_threads",
        "create_private_threads",
        "embed_links",
        "attach_files",
        "add_reactions",
        "use_external_emojis",
        "use_external_stickers",
        "mention_everyone",
        "manage_messages",
        "read_message_history",
        "send_tts_messages",
        "use_application_commands",
    ],
    "Voice": [
        "connect",
        "speak",
        "stream",
        "use_embedded_activities",
        "mute_members",
        "deafen_members",
        "move_members",
        "use_soundboard",
        "use_external_sounds",
        "priority_speaker",
        "request_to_speak",
    ],
    "Advanced": [
        "administrator",
        "manage_events",
        "manage_threads",
    ],
}


def _format_group(perms: discord.Permissions, names: list[str]) -> str:
    lines: list[str] = []
    for name in names:
        value = getattr(perms, name, None)
        if value is None:
            continue
        icon = MESSAGE_EMOJIS.success if value else MESSAGE_EMOJIS.failed
        label = name.replace("_", " ").title()
        lines.append(f"{icon} {label}")
    return "\n".join(lines) if lines else "-"


class Permissions(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="permissions",
        aliases=["perms"],
        description="Show a member's resolved permissions in this channel",
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 5)
    async def permissions(
        self,
        ctx: commands.Context,
        member: discord.Member | None = None,
    ) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

        target = member or ctx.author

        channel_perms = ctx.channel.permissions_for(target)

        if channel_perms.administrator:
            summary = "**Administrator** - all permissions granted"
        else:
            allowed = sum(1 for _, v in channel_perms if v)
            total = sum(1 for _ in channel_perms)
            summary = f"{allowed}/{total} permissions granted"

        embed = request_embed(
            ctx=ctx,
            title=f"Permissions · {target.display_name}",
            description=f"{summary}\n\u200b",
        )

        embed.set_thumbnail(url=target.display_avatar.url)

        for group_name, perm_names in _PERM_GROUPS.items():
            value = _format_group(channel_perms, perm_names)
            embed.add_field(name=group_name, value=value, inline=True)

        embed.set_footer(
            text=f"Requested by {ctx.author} · #{ctx.channel.name}",
            icon_url=ctx.author.display_avatar.url,
        )

        await send_msg(
            ctx,
            embed=embed,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Permissions(bot))
