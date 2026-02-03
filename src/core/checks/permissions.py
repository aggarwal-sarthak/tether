from __future__ import annotations

from typing import TYPE_CHECKING, Any

import discord
from discord import app_commands
from discord.ext import commands

if TYPE_CHECKING:
    from collections.abc import Iterable

_DEFAULT_AUTHOR_PERMS = {
    "send_messages": True,
    "read_messages": True,
}

_DEFAULT_BOT_PERMS = {
    "send_messages": True,
    "read_messages": True,
    "embed_links": True,
}


def _normalize_permissions(perms: dict[str, bool] | Iterable[str] | None) -> dict[str, bool]:
    if perms is None:
        return {}
    if isinstance(perms, dict):
        return {name: bool(required) for name, required in perms.items()}
    if isinstance(perms, (list, set, tuple)):
        return {name: True for name in perms}
    raise TypeError("permissions must be a dict[str, bool], iterable[str], or None")


def _merge_permissions(
    base: dict[str, bool],
    extra: dict[str, bool],
) -> dict[str, bool]:
    merged = dict(base)
    merged.update(extra)
    return merged


async def _evaluate_permissions(
    *,
    bot: commands.Bot,
    guild: discord.Guild | None,
    user: discord.abc.User,
    author_required: dict[str, bool],
    bot_required: dict[str, bool],
    allow_admin: bool,
    allow_owner: bool,
) -> None:
    if guild is None:
        return

    if allow_owner and await bot.is_owner(user):
        return

    member = guild.get_member(user.id)
    if member is None:
        raise commands.MissingPermissions(list(author_required))

    perms = member.guild_permissions

    if allow_admin and perms.administrator:
        return

    missing_author = [name for name, required in author_required.items() if required and not getattr(perms, name, False)]
    if missing_author:
        raise commands.MissingPermissions(missing_author)

    if bot_required:
        bot_member = guild.me
        if bot_member is None:
            raise commands.BotMissingPermissions(list(bot_required))

        bot_perms = bot_member.guild_permissions
        missing_bot = [name for name, required in bot_required.items() if required and not getattr(bot_perms, name, False)]
        if missing_bot:
            raise commands.BotMissingPermissions(missing_bot)


def require_permissions(
    *,
    author: dict[str, bool] | Iterable[str] | None = None,
    bot: dict[str, bool] | Iterable[str] | None = None,
    allow_admin: bool = True,
    allow_owner: bool = True,
    guild_only: bool = True,
) -> Any:
    author_required = _merge_permissions(
        _DEFAULT_AUTHOR_PERMS,
        _normalize_permissions(author),
    )
    bot_required = _merge_permissions(
        _DEFAULT_BOT_PERMS,
        _normalize_permissions(bot),
    )

    slash_visible_perms = {name: required for name, required in author_required.items() if name not in _DEFAULT_AUTHOR_PERMS and required}

    def decorator(func):
        func.__tether_permissions__ = {
            "author": author_required,
            "bot": bot_required,
            "allow_admin": allow_admin,
            "allow_owner": allow_owner,
            "guild_only": guild_only,
        }

        async def prefix_predicate(ctx: commands.Context) -> bool:
            if guild_only and ctx.guild is None:
                raise commands.NoPrivateMessage()

            await _evaluate_permissions(
                bot=ctx.bot,
                guild=ctx.guild,
                user=ctx.author,
                author_required=author_required,
                bot_required=bot_required,
                allow_admin=allow_admin,
                allow_owner=allow_owner,
            )
            return True

        async def slash_predicate(interaction: discord.Interaction) -> bool:
            if guild_only and interaction.guild is None:
                raise app_commands.NoPrivateMessage()

            await _evaluate_permissions(
                bot=interaction.client,
                guild=interaction.guild,
                user=interaction.user,
                author_required=author_required,
                bot_required=bot_required,
                allow_admin=allow_admin,
                allow_owner=allow_owner,
            )
            return True

        wrapped = commands.check(prefix_predicate)(func)
        wrapped = app_commands.check(slash_predicate)(wrapped)

        if guild_only:
            wrapped = app_commands.guild_only()(wrapped)

        if slash_visible_perms:
            wrapped = app_commands.default_permissions(**slash_visible_perms)(wrapped)

        return wrapped

    return decorator
