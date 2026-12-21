from __future__ import annotations

import asyncio

import discord
from discord import app_commands
from discord.ext import commands

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.riot import resolve_valorant_account
from src.core.utils.send import defer_interaction, send_msg

_AGENT_COUNT = 15


def _mastery_level(agent: dict) -> int:
    flourish = agent.get("flourish") or {}
    return flourish.get("long_level") or flourish.get("short_level") or 0


class VMastery(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _playable_agents(self) -> list[dict]:
        agents = await self.bot.valorant_api.get_agents()
        return [a for a in agents if a.get("isPlayableCharacter", True) and a.get("uuid")]

    @commands.hybrid_command(
        name="vmastery",
        description="Show Valorant agent mastery levels, or one agent in detail",
        aliases=["vagents", "vagentmastery"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 60)
    async def vmastery(self, ctx: commands.Context, riot: str | None = None, agent: str | None = None) -> None:
        await defer_interaction(ctx)

        if riot and "#" not in riot and agent is None:
            riot, agent = None, riot

        playable = await self._playable_agents()
        selected = None
        if agent:
            selected = next((a for a in playable if a.get("displayName", "").lower() == agent.strip().lower()), None)
            if selected is None:
                embed = request_embed(ctx=ctx, title="Unknown Agent", description=f"No agent named `{agent}`.")
                await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
                return

        account = await resolve_valorant_account(ctx, self.bot, riot)
        if account is None:
            return

        data = account["data"]
        platforms = data.get("platforms") or []
        if not platforms:
            embed = request_embed(ctx=ctx, title="No Platform Data", description="No platform information is available for this account.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        result, card = await asyncio.gather(
            self.bot.henrik.get_agent_mastery(data["region"], platforms[0], data["name"], data["tag"], selected["uuid"] if selected else None),
            self.bot.valorant_api.get_card(data.get("card"), "smallArt"),
        )
        result_data = (result or {}).get("data") or {}

        if selected:
            mastery = result_data.get("mastery")
            if not mastery:
                embed = request_embed(ctx=ctx, title="No Mastery Data", description=f"No {selected['displayName']} mastery is available for this account.")
                await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
                return
            embed = self._agent_embed(ctx, data, selected, mastery)
        else:
            agents = result_data.get("agents") or []
            if not agents:
                embed = request_embed(ctx=ctx, title="No Mastery Data", description="No agent mastery is available for this account.")
                await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
                return
            names = {a.get("uuid"): a.get("displayName") for a in playable}
            agents.sort(key=_mastery_level, reverse=True)
            lines = []
            for entry in agents[:_AGENT_COUNT]:
                info = entry.get("agent") or {}
                name = info.get("name") or names.get(info.get("id")) or "Unknown"
                lines.append(f"**{name}** · Level `{_mastery_level(entry)}`")
            embed = request_embed(
                ctx=ctx,
                title=f"{data['name']}#{data['tag']} . Agent Mastery",
                description="\n".join(lines),
            )
            if card:
                embed.set_thumbnail(url=card)

        await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)

    def _agent_embed(self, ctx: commands.Context, data: dict, agent: dict, mastery: dict) -> discord.Embed:
        embed = request_embed(
            ctx=ctx,
            title=f"{data['name']}#{data['tag']} . {agent['displayName']} Mastery",
            description=f"Level `{_mastery_level(mastery)}`",
        )
        tracks = [f"{t.get('name') or 'Track'}: `{t.get('level') or 0}`" for t in mastery.get("tracks") or []]
        if tracks:
            embed.add_field(name="Tracks", value="\n".join(tracks)[:1024], inline=False)
        modules = [
            f"{(m.get('stat') or {}).get('name') or m.get('name') or 'Stat'}: `{m.get('value', 0):g}`"
            for m in mastery.get("modules") or []
            if isinstance(m.get("value"), (int, float))
        ]
        if modules:
            embed.add_field(name="Stats", value="\n".join(modules)[:1024], inline=False)
        if agent.get("displayIcon"):
            embed.set_thumbnail(url=agent["displayIcon"])
        return embed

    @vmastery.autocomplete("agent")
    async def agent_autocomplete(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        names = sorted(a["displayName"] for a in await self._playable_agents() if a.get("displayName"))
        return [app_commands.Choice(name=n, value=n) for n in names if current.lower() in n.lower()][:25]


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VMastery(bot))
