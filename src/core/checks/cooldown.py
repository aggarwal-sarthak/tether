from __future__ import annotations

import time
from typing import Any

from discord import Interaction, app_commands
from discord.ext import commands

from src.config.env import OWNER_IDS

_BUCKET_MAX = 10_000
_USER_BUCKET = commands.BucketType.user


def hybrid_cooldown(rate: int, per: float) -> Any:
    """Per-user rate limit applied to both prefix and slash invocations."""
    base_cooldown = commands.Cooldown(rate, per)
    buckets: dict[int, tuple[commands.Cooldown, float]] = {}

    async def predicate(ctx: commands.Context | Interaction) -> bool:
        if isinstance(ctx, commands.Context):
            key = ctx.author.id
        elif isinstance(ctx, Interaction):
            key = ctx.user.id
        else:
            return True

        if key in OWNER_IDS:
            return True

        now = time.monotonic()

        entry = buckets.get(key)
        if entry is None:
            cooldown = base_cooldown.copy()
            buckets[key] = (cooldown, now)
        else:
            cooldown, _ = entry
            buckets[key] = (cooldown, now)

        if len(buckets) > _BUCKET_MAX:
            oldest = next(iter(buckets))
            if oldest != key:
                del buckets[oldest]

        retry_after = cooldown.update_rate_limit(now)
        if retry_after:
            raise commands.CommandOnCooldown(cooldown, retry_after, _USER_BUCKET)

        return True

    def decorator(func: Any) -> Any:
        wrapped = commands.check(predicate)(func)
        wrapped = app_commands.check(predicate)(wrapped)
        return wrapped

    return decorator
