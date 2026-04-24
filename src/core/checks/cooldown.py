import time
from typing import Any

from discord import Interaction
from discord.ext import commands

from src.config.env import OWNER_IDS

_BUCKET_MAX = 10_000
_BUCKET_TTL = 3600.0


def hybrid_cooldown(
    rate: int,
    per: float,
    *,
    bucket: commands.BucketType = commands.BucketType.user,
) -> Any:
    base_cooldown = commands.Cooldown(rate, per)
    buckets: dict[int, tuple[commands.Cooldown, float]] = {}

    async def predicate(ctx) -> bool:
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
            cutoff = now - _BUCKET_TTL
            stale = [k for k, (_, last) in buckets.items() if last < cutoff]
            for k in stale:
                del buckets[k]

        retry_after = cooldown.update_rate_limit(now)
        if retry_after:
            raise commands.CommandOnCooldown(cooldown, retry_after, bucket)

        return True

    def decorator(func):
        return commands.check(predicate)(func)

    return decorator
