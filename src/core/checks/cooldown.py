import time
from typing import Any

from discord import Interaction
from discord.ext import commands

from src.config.env import OWNER_IDS


def hybrid_cooldown(
    rate: int,
    per: float,
    *,
    bucket: commands.BucketType = commands.BucketType.user,
) -> Any:
    base_cooldown = commands.Cooldown(rate, per)
    buckets: dict[int, commands.Cooldown] = {}

    async def predicate(ctx) -> bool:
        if isinstance(ctx, commands.Context):
            if ctx.author.id in OWNER_IDS:
                return True
        elif isinstance(ctx, Interaction):
            if ctx.user.id in OWNER_IDS:
                return True
        else:
            return True

        now = time.monotonic()

        if isinstance(ctx, commands.Context):
            key = ctx.author.id
        elif isinstance(ctx, Interaction):
            key = ctx.user.id
        else:
            return True

        cooldown = buckets.get(key)
        if cooldown is None:
            cooldown = base_cooldown.copy()
            buckets[key] = cooldown

        retry_after = cooldown.update_rate_limit(now)
        if retry_after:
            raise commands.CommandOnCooldown(cooldown, retry_after, bucket)

        return True

    def decorator(func):
        func.__tether_cooldown__ = {
            "rate": rate,
            "per": per,
            "bucket": bucket,
        }

        return commands.check(predicate)(func)

    return decorator
