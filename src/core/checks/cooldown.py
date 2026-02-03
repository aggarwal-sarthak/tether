import time
from typing import Any

from discord import app_commands
from discord.ext import commands


def hybrid_cooldown(
    rate: int,
    per: float,
    *,
    bucket: commands.BucketType = commands.BucketType.user,
) -> Any:
    mapping = commands.CooldownMapping.from_cooldown(rate, per, bucket)

    async def predicate(ctx_or_interaction) -> bool:
        now = time.time()
        bucket_obj = mapping.get_bucket(ctx_or_interaction)
        retry_after = bucket_obj.update_rate_limit(now)

        if retry_after:
            raise commands.CommandOnCooldown(bucket_obj, retry_after, bucket)

        return True

    def decorator(func):
        func.__tether_cooldown__ = {
            "rate": rate,
            "per": per,
            "bucket": bucket,
        }

        wrapped = commands.check(predicate)(func)
        wrapped = app_commands.check(predicate)(wrapped)
        return wrapped

    return decorator
