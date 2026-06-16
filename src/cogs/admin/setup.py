from __future__ import annotations

import asyncio
import contextlib

import discord
from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.muted import get_muted_config, set_muted_config
from src.core.utils.send import defer_interaction, send_msg
from src.core.views.base import TetherView

_MUTED_CATEGORY_NAME = "muted"
_MUTED_TEXT_NAME = "muted-chat"
_MUTED_VOICE_NAME = "muted-vc"

_TEXT_DENY = discord.PermissionOverwrite(
    view_channel=False,
    send_messages=False,
    send_messages_in_threads=False,
    add_reactions=False,
    create_public_threads=False,
    create_private_threads=False,
)
_VOICE_DENY = discord.PermissionOverwrite(
    view_channel=False,
    connect=False,
    speak=False,
    stream=False,
    send_messages=False,
)
_MUTED_CHAT_ALLOW = discord.PermissionOverwrite(
    view_channel=True,
    send_messages=True,
    read_message_history=True,
)
_MUTED_VC_ALLOW = discord.PermissionOverwrite(
    view_channel=True,
    connect=True,
    speak=True,
)
_EVERYONE_DENY_CAT = discord.PermissionOverwrite(
    view_channel=False,
)


class _ConfirmView(TetherView):
    def __init__(self, *, author_id: int, timeout: float = 60) -> None:
        super().__init__(timeout=timeout)
        self.author_id = author_id
        self.confirmed: bool | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await self.owner_check(interaction, self.author_id, message="Not your prompt.")

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        self.confirmed = True
        await self._disable_all()
        await interaction.response.edit_message(view=self)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        self.confirmed = False
        await self._disable_all()
        await interaction.response.edit_message(view=self)
        self.stop()


async def _sync_role_to_channel(
    channel: discord.abc.GuildChannel,
    muted_role: discord.Role,
    skip_ids: set[int],
) -> None:
    if channel.id in skip_ids:
        return

    if isinstance(channel, discord.CategoryChannel):
        deny = discord.PermissionOverwrite(
            view_channel=False,
            send_messages=False,
            send_messages_in_threads=False,
            add_reactions=False,
            create_public_threads=False,
            create_private_threads=False,
            connect=False,
            speak=False,
            stream=False,
        )
    elif isinstance(channel, (discord.VoiceChannel, discord.StageChannel)):
        deny = _VOICE_DENY
    else:
        deny = _TEXT_DENY

    with contextlib.suppress(discord.HTTPException):
        await channel.set_permissions(muted_role, overwrite=deny)


async def _sync_all(
    guild: discord.Guild,
    muted_role: discord.Role,
    skip_ids: set[int],
) -> None:
    tasks = [_sync_role_to_channel(ch, muted_role, skip_ids) for ch in guild.channels]
    await asyncio.gather(*tasks, return_exceptions=True)


async def _resolve_muted_channels(
    guild: discord.Guild,
    muted_role: discord.Role,
    cfg: dict,
) -> tuple[discord.TextChannel, discord.VoiceChannel, discord.CategoryChannel]:
    """Return (text_channel, voice_channel), creating missing ones."""
    everyone = guild.default_role

    cat_id = cfg.get("category")
    text_id = cfg.get("text")
    voice_id = cfg.get("voice")

    category: discord.CategoryChannel | None = guild.get_channel(cat_id) if cat_id else None  # type: ignore[assignment]
    text_ch: discord.TextChannel | None = guild.get_channel(text_id) if text_id else None  # type: ignore[assignment]
    voice_ch: discord.VoiceChannel | None = guild.get_channel(voice_id) if voice_id else None  # type: ignore[assignment]

    cat_overwrites = {
        everyone: _EVERYONE_DENY_CAT,
        muted_role: discord.PermissionOverwrite(view_channel=True),
    }

    if category is None:
        category = await guild.create_category(
            _MUTED_CATEGORY_NAME,
            overwrites=cat_overwrites,
        )
    else:
        with contextlib.suppress(discord.HTTPException):
            await category.edit(overwrites=cat_overwrites)

    text_overwrites = {
        everyone: _EVERYONE_DENY_CAT,
        muted_role: _MUTED_CHAT_ALLOW,
    }
    voice_overwrites = {
        everyone: _EVERYONE_DENY_CAT,
        muted_role: _MUTED_VC_ALLOW,
    }

    if text_ch is None:
        text_ch = await guild.create_text_channel(
            _MUTED_TEXT_NAME,
            category=category,
            overwrites=text_overwrites,
        )
    elif text_ch.category_id != category.id:
        with contextlib.suppress(discord.HTTPException):
            await text_ch.edit(category=category, overwrites=text_overwrites)

    if voice_ch is None:
        voice_ch = await guild.create_voice_channel(
            _MUTED_VOICE_NAME,
            category=category,
            overwrites=voice_overwrites,
        )
    elif voice_ch.category_id != category.id:
        with contextlib.suppress(discord.HTTPException):
            await voice_ch.edit(category=category, overwrites=voice_overwrites)

    return text_ch, voice_ch, category


async def _run_setup(
    ctx: commands.Context,
    bot: commands.Bot,
    guild: discord.Guild,
    role: discord.Role,
    cfg: dict,
    *,
    msg: discord.Message | None = None,
) -> None:
    skip_ids: set[int] = set()
    text_ch, voice_ch, category = await _resolve_muted_channels(guild, role, cfg)
    skip_ids.update({text_ch.id, voice_ch.id, category.id})

    await _sync_all(guild, role, skip_ids)
    await set_muted_config(
        bot,
        guild.id,
        role_id=role.id,
        category_id=category.id,
        text_id=text_ch.id,
        voice_id=voice_ch.id,
    )

    channel_count = len([ch for ch in guild.channels if not isinstance(ch, discord.CategoryChannel)])

    embed = request_embed(
        ctx=ctx,
        title="Muted Role Setup Complete",
        description=(
            f"{MESSAGE_EMOJIS.success} Muted role configured and synced across **{channel_count} channels**.\n\n"
            f"Members with {role.mention} will not be able to view or interact in any channel.\n"
            f"They can still access {text_ch.mention} and the muted voice channel to communicate."
        ),
    )
    embed.add_field(name="Role", value=role.mention, inline=True)
    embed.add_field(name="Muted Chat", value=text_ch.mention, inline=True)
    embed.add_field(name="Muted VC", value=voice_ch.mention, inline=True)

    if msg:
        with contextlib.suppress(discord.HTTPException):
            await msg.edit(embed=embed, view=None)
    else:
        await send_msg(ctx, embed=embed)


class Setup(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_group(
        name="setup",
        description="Server setup commands",
        invoke_without_command=True,
        ignore_extra=False,
    )
    @require_permissions(author=["manage_guild"])
    async def setup(self, ctx: commands.Context) -> None:
        embed = request_embed(
            ctx=ctx,
            title="Setup Commands",
            description="`setup mutedrole <role>` - Set the muted role and sync channel permissions",
        )
        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    @setup.command(
        name="mutedrole",
        description="Set the muted role and sync channel permissions",
    )
    @require_permissions(author=["manage_guild"], bot=["manage_channels", "manage_roles"])
    @hybrid_cooldown(1, 30)
    async def mutedrole(self, ctx: commands.Context, role: discord.Role) -> None:
        await defer_interaction(ctx)

        if ctx.guild is None:
            return

        guild = ctx.guild
        cfg = await get_muted_config(self.bot, guild.id)

        existing_role_id: int | None = cfg.get("role")
        existing_role = guild.get_role(existing_role_id) if existing_role_id else None

        if existing_role is not None and existing_role_id != role.id:
            # Replacing an existing role
            description = (
                f"{MESSAGE_EMOJIS.warning} A muted role is already configured.\n\n"
                f"**Current role:** {existing_role.mention}\n"
                f"**New role:** {role.mention}\n\n"
                "This will re-sync all channel permissions with the new role. Continue?"
            )
            title = "Replace Muted Role"
        else:
            # Fresh setup (or re-confirming same role)
            channel_count = len([ch for ch in guild.channels if not isinstance(ch, discord.CategoryChannel)])
            description = (
                f"{MESSAGE_EMOJIS.warning} This will sync {role.mention} across **{channel_count} channels**, "
                f"creating a muted category with a text and voice channel.\n\n"
                "Continue with setup?"
            )
            title = "Confirm Muted Role Setup"

        view = _ConfirmView(author_id=ctx.author.id)
        embed = request_embed(ctx=ctx, title=title, description=description)
        msg = await send_msg(ctx, embed=embed, view=view)
        await view.wait()

        if not view.confirmed:
            cancelled_embed = request_embed(
                ctx=ctx,
                title="Setup Cancelled",
                description=f"{MESSAGE_EMOJIS.failed} Muted role setup was cancelled. No changes were made.",
            )
            if msg:
                with contextlib.suppress(discord.HTTPException):
                    await msg.edit(embed=cancelled_embed, view=None)
            return

        await _run_setup(ctx, self.bot, guild, role, cfg, msg=msg)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Setup(bot))
