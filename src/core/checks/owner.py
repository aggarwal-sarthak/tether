from __future__ import annotations

from typing import Any

from discord.ext import commands

from src.config.env import OWNER_IDS


def require_owner() -> Any:
    """Restrict a command to bot owners defined in OWNER_IDS.

    Raises commands.NotOwner (a CheckFailure subclass) so the global
    error handler can suppress it cleanly, matching the existing pattern.
    """

    async def predicate(ctx: commands.Context) -> bool:
        if ctx.author.id not in OWNER_IDS:
            raise commands.NotOwner()
        return True

    return commands.check(predicate)
