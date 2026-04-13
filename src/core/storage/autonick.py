from __future__ import annotations

import secrets
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.core.bot import Tether

from src.config.env import GUILD_COLLECTION
from src.core.storage.base import get_guild_field, pull_guild_field, push_guild_field

MAX_AUTONICK_RULES = 5


def generate_rule_id() -> str:
    return secrets.token_hex(4)


async def get_autonick_configs(
    bot: "Tether",
    guild_id: int,
) -> list[dict[str, Any]]:
    value = await get_guild_field(bot, guild_id, "autonick.configs")
    if not isinstance(value, list):
        return []
    return [cfg for cfg in value if isinstance(cfg, dict)]


async def add_autonick_config(
    bot: "Tether",
    guild_id: int,
    config: dict[str, Any],
) -> bool:
    configs = await get_autonick_configs(bot, guild_id)
    if len(configs) >= MAX_AUTONICK_RULES:
        return False

    for existing in configs:
        if (
            existing.get("target") == config.get("target")
            and existing.get("trigger") == config.get("trigger")
            and existing.get("role_id") == config.get("role_id")
            and existing.get("prefix") == config.get("prefix")
            and existing.get("suffix") == config.get("suffix")
        ):
            return False

    await push_guild_field(bot, guild_id, "autonick.configs", config)

    return True


async def remove_autonick_config(
    bot: "Tether",
    guild_id: int,
    rule_id: str,
) -> bool:
    modified = await pull_guild_field(
        bot,
        guild_id,
        "autonick.configs",
        {"id": rule_id},
    )
    return modified > 0


def build_autonick_config(
    target: str,
    trigger: str,
    role_id: int | None,
    prefix: str | None,
    suffix: str | None,
    priority: int,
) -> dict[str, Any]:
    return {
        "id": generate_rule_id(),
        "enabled": True,
        "target": target,
        "trigger": trigger,
        "role_id": role_id,
        "prefix": prefix,
        "suffix": suffix,
        "priority": priority,
    }


async def toggle_autonick_config(
    bot: "Tether",
    guild_id: int,
    rule_id: str,
) -> bool:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    configs = await get_autonick_configs(bot, guild_id)

    for config in configs:
        if config.get("id") == rule_id:
            new_state = not bool(config.get("enabled"))

            await collection.update_one(
                {"_id": guild_id},
                {"$set": {"autonick.configs.$[elem].enabled": new_state}},
                array_filters=[{"elem.id": rule_id}],
            )
            return True

    return False
