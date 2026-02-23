from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.config.env import GUILD_COLLECTION

if TYPE_CHECKING:
    from src.core.bot import Tether

import secrets

MAX_AUTONICK_RULES = 5


def generate_rule_id() -> str:
    return secrets.token_hex(4)


async def get_autonick_configs(
    bot: "Tether",
    guild_id: int,
) -> list[dict[str, Any]]:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    doc = await collection.find_one(
        {"_id": guild_id},
        {"_id": 0, "autonick.configs": 1},
    )

    if not doc:
        return []

    return doc.get("autonick", {}).get("configs", [])


async def add_autonick_config(
    bot: "Tether",
    guild_id: int,
    config: dict[str, Any],
) -> bool:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    doc = await collection.find_one(
        {"_id": guild_id},
        {"_id": 0, "autonick.configs": 1},
    )

    configs: list[dict[str, Any]] = []

    if doc:
        configs = doc.get("autonick", {}).get("configs", [])

        if len(configs) >= MAX_AUTONICK_RULES:
            return False

        for existing in configs:
            if (
                existing["target"] == config["target"]
                and existing["trigger"] == config["trigger"]
                and existing.get("role_id") == config.get("role_id")
                and existing.get("prefix") == config.get("prefix")
                and existing.get("suffix") == config.get("suffix")
            ):
                return False

    await collection.update_one(
        {"_id": guild_id},
        {"$push": {"autonick.configs": config}},
        upsert=True,
    )

    return True


async def remove_autonick_config(
    bot: "Tether",
    guild_id: int,
    rule_id: str,
) -> bool:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    result = await collection.update_one(
        {"_id": guild_id},
        {"$pull": {"autonick.configs": {"id": rule_id}}},
    )

    return result.modified_count > 0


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
    bot,
    guild_id: int,
    rule_id: str,
) -> bool:
    collection = bot.mongo.collection(GUILD_COLLECTION)

    doc = await collection.find_one(
        {"_id": guild_id},
        {"_id": 0, "autonick.configs": 1},
    )

    if not doc:
        return False

    configs = doc.get("autonick", {}).get("configs", [])

    for config in configs:
        if config["id"] == rule_id:
            new_state = not config["enabled"]

            await collection.update_one(
                {"_id": guild_id},
                {"$set": {"autonick.configs.$[elem].enabled": new_state}},
                array_filters=[{"elem.id": rule_id}],
            )
            return True

    return False
