from __future__ import annotations

from collections import defaultdict
from contextlib import suppress

import discord
from discord.ext import commands

from src.constants.views import DEFAULT_TIMEOUT
from src.core.embed.factory import request_embed
from src.config.env import INVITE_URL, SUPPORT_SERVER_URL, VOTE_URL, WEBAPP_URL

CATEGORY_LABELS: dict[str, str] = {
    "admin": "Admin",
    "moderation": "Moderation",
    "utility": "Utility",
    "information": "Information",
    "valorant": "Valorant",
    "developer": "Developer",
}

CATEGORY_DESCRIPTIONS: dict[str, str] = {
    "admin": "Server configuration and management",
    "moderation": "Member and channel moderation",
    "utility": "Useful everyday tools",
    "information": "Bot and server info",
    "valorant": "Valorant stats and profiles",
    "developer": "Bot developer tools",
}


def _collect_categories(
    bot: commands.Bot,
    *,
    is_developer: bool,
) -> dict[str, list[commands.Command]]:
    categories: dict[str, list[commands.Command]] = defaultdict(list)
    seen: set[str] = set()

    for command in bot.walk_commands():
        if command.cog is None or command.parent is not None or command.hidden:
            continue

        name = command.name
        if name in seen:
            continue
        seen.add(name)

        module = command.cog.__module__
        parts = module.split(".")
        category = parts[2] if len(parts) >= 3 else "other"

        if category == "developer" and not is_developer:
            continue

        categories[category].append(command)

    return dict(categories)


def _overview_embed(
    ctx: commands.Context,
    bot: commands.Bot,
    categories: dict[str, list[commands.Command]],
) -> discord.Embed:
    embed = request_embed(
        ctx=ctx,
        title="Help Menu",
        description="Select a category from the dropdown to view its commands.",
    )

    if bot.user and bot.user.avatar:
        embed.set_thumbnail(url=bot.user.avatar.url)

    for cat in sorted(categories):
        label = CATEGORY_LABELS.get(cat, cat.title())
        desc = CATEGORY_DESCRIPTIONS.get(cat, "")
        count = len(categories[cat])
        embed.add_field(
            name=f"{label} ({count})",
            value=desc or "​",
            inline=True,
        )

    total = sum(len(v) for v in categories.values())
    embed.set_footer(text=f"{total} commands available")

    return embed


def _category_embed(
    ctx: commands.Context,
    category: str,
    commands_list: list[commands.Command],
) -> discord.Embed:
    label = CATEGORY_LABELS.get(category, category.title())

    sorted_cmds = sorted(commands_list, key=lambda c: c.name)

    embed = request_embed(
        ctx=ctx,
        title=label,
        description=f"`{len(sorted_cmds)}` commands  •  `{ctx.clean_prefix}help <command>` for details",
    )

    # Split into two columns of command names
    mid = (len(sorted_cmds) + 1) // 2
    left = sorted_cmds[:mid]
    right = sorted_cmds[mid:]

    def col_lines(cmds: list[commands.Command]) -> str:
        return "\n".join(f"`{c.name}`" for c in cmds)

    embed.add_field(name="Commands", value=col_lines(left) or "​", inline=True)
    if right:
        embed.add_field(name="​", value=col_lines(right), inline=True)

    embed.set_footer(text=f"{ctx.clean_prefix}help <command> shows usage, cooldown, and permissions")

    return embed


class CategorySelect(discord.ui.Select):
    def __init__(
        self,
        ctx: commands.Context,
        categories: dict[str, list[commands.Command]],
        author_id: int,
    ) -> None:
        self.ctx = ctx
        self.categories = categories
        self.author_id = author_id

        options = [
            discord.SelectOption(
                label=CATEGORY_LABELS.get(cat, cat.title()),
                value=cat,
                description=CATEGORY_DESCRIPTIONS.get(cat, ""),
            )
            for cat in sorted(categories)
        ]

        super().__init__(
            placeholder="Choose a category...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "This menu is not for you.", ephemeral=True
            )
            return

        selected = self.values[0]
        cmds = self.categories.get(selected, [])
        embed = _category_embed(self.ctx, selected, cmds)
        await interaction.response.edit_message(embed=embed)


class HelpMenuView(discord.ui.View):
    def __init__(
        self,
        ctx: commands.Context,
        bot: commands.Bot,
        categories: dict[str, list[commands.Command]],
        author_id: int,
        *,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        super().__init__(timeout=timeout)
        self.message: discord.Message | None = None

        self.add_item(CategorySelect(ctx, categories, author_id))

        self.add_item(discord.ui.Button(label="Invite", url=INVITE_URL, style=discord.ButtonStyle.link, row=1))
        self.add_item(discord.ui.Button(label="Support", url=SUPPORT_SERVER_URL, style=discord.ButtonStyle.link, row=1))
        self.add_item(discord.ui.Button(label="Vote", url=VOTE_URL, style=discord.ButtonStyle.link, row=1))
        if WEBAPP_URL:
            self.add_item(discord.ui.Button(label="Website", url=WEBAPP_URL, style=discord.ButtonStyle.link, row=1))

    async def on_timeout(self) -> None:
        for item in self.children:
            if isinstance(item, discord.ui.Select):
                item.disabled = True
        if self.message:
            with suppress(discord.HTTPException):
                await self.message.edit(view=self)
