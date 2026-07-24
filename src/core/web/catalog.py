from __future__ import annotations

from src.core.storage.commands import command_category

_DEFAULT_PERMS = {"send_messages", "view_channel", "embed_links"}


def _get_command_permissions(command) -> list[str]:
    perms = getattr(command.callback, "__tether_permissions__", None)
    if not perms:
        return []
    return [
        n.replace("_", " ").title()
        for n, r in perms.get("author", {}).items()
        if r and n not in _DEFAULT_PERMS
    ]


def _serialize_command(command, category: str) -> dict:
    subs = []
    if hasattr(command, "commands"):
        subs = sorted(c.name for c in command.commands)

    return {
        "name": command.qualified_name,
        "description": command.description or command.help or "",
        "category": category,
        "subcommands": subs,
        "permissions": _get_command_permissions(command),
    }


def build_command_catalog(bot) -> list[dict]:
    result: list[dict] = []
    seen: set[str] = set()

    for command in bot.walk_commands():
        if command.hidden:
            continue
        if command.parent is not None:
            continue
        if command.cog is None:
            continue

        category = command_category(command)

        if category == "developer":
            continue

        name = command.qualified_name
        if name in seen:
            continue
        seen.add(name)

        result.append(_serialize_command(command, category))

    result.sort(key=lambda c: (c["category"], c["name"]))
    return result
