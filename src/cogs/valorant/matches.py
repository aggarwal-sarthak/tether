from __future__ import annotations

import asyncio
import io
from typing import Any

import discord
from discord.ext import commands
from PIL import ImageFont

from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.storage.users import get_user_valorant
from src.core.utils.riot import resolve_riot_id
from src.core.utils.send import defer_interaction, send_msg
from src.core.utils.valorant_image import (
    build_agent_icon_map,
    build_rank_icon_map,
    extract_scoreboard,
    fetch_map_splash,
    render_scoreboard,
)
from src.core.views.matches import MatchSelectorView


class VMatch(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._font_cache: dict[int, ImageFont.FreeTypeFont] = {}

    @property
    def henrik(self) -> Any:
        return self.bot.henrik

    @property
    def valorant_api(self) -> Any:
        return self.bot.valorant_api

    async def _get_icon_map(self) -> dict[str, Any]:
        if not hasattr(self.bot, "_agent_icon_cache"):
            agents = await self.valorant_api.get_agents()
            self.bot._agent_icon_cache = await build_agent_icon_map(agents, self.valorant_api._session)
        return self.bot._agent_icon_cache

    async def _get_rank_icon_map(self) -> dict[int, Any]:
        if not hasattr(self.bot, "_rank_icon_cache"):
            rank_map = await self.valorant_api.get_rank_map()
            self.bot._rank_icon_cache = await build_rank_icon_map(rank_map, self.valorant_api._session)
        return self.bot._rank_icon_cache

    async def _resolve_account(self, ctx: commands.Context, riot: str | None) -> dict[str, Any] | None:
        if not riot:
            valorant = await get_user_valorant(self.bot, ctx.author.id)

            if not valorant or not valorant.get("puuid"):
                embed = request_embed(ctx=ctx, title="No Account Linked", description="Link an account using `vaccount set`.")
                await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
                return None

            return await self.henrik.get_account_by_puuid(valorant["puuid"])

        parsed = await resolve_riot_id(ctx, riot)
        if parsed is None:
            return None

        riot_name, riot_tag = parsed
        return await self.henrik.get_account(riot_name, riot_tag)

    async def _render_match(self, region: str, match_id: str) -> discord.File:
        match_details = await self.henrik.get_match_details(region, match_id)
        match_data = match_details.get("data")
        if not match_data:
            raise ValueError("Match data unavailable")

        map_id = match_data["metadata"]["map"].get("id", "")
        icon_map, rank_icon_map, map_splash = await asyncio.gather(
            self._get_icon_map(),
            self._get_rank_icon_map(),
            fetch_map_splash(map_id, self.valorant_api._session),
        )

        team_a, team_b, team_a_info, team_b_info = extract_scoreboard(match_data, rank_icon_map)

        image_bytes = await asyncio.get_running_loop().run_in_executor(
            None,
            render_scoreboard,
            team_a,
            team_b,
            team_a_info,
            team_b_info,
            match_data["metadata"]["map"]["name"],
            map_splash,
            icon_map,
            self._font_cache,
        )

        return discord.File(io.BytesIO(image_bytes), filename="scoreboard.png")

    @commands.hybrid_command(
        name="vmatch",
        description="Show valorant match scoreboard",
        aliases=["vscoreboard", "vscore", "vlastmatch", "valorantmatch"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 600)
    async def vmatch(self, ctx: commands.Context, riot: str | None = None) -> None:
        await defer_interaction(ctx)

        account = await self._resolve_account(ctx, riot)

        if not account or not account.get("data"):
            embed = request_embed(ctx=ctx, title="Account Not Found", description="Account does not exist or profile is private.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        data = account["data"]
        region, name, tag = data["region"], data["name"], data["tag"]

        matches = await self.henrik.get_stored_matches(region, name, tag)
        match_list = matches.get("data") or []

        if not match_list:
            embed = request_embed(ctx=ctx, title="No Matches Found", description="No recent matches available.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        first_id = match_list[0]["meta"]["id"]

        try:
            file = await self._render_match(region, first_id)
        except ValueError:
            embed = request_embed(ctx=ctx, title="Match Not Found", description="Unable to retrieve match details.")
            await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
            return

        async def on_match_select(interaction: discord.Interaction, match_id: str) -> None:
            try:
                new_file = await self._render_match(region, match_id)
                await interaction.edit_original_response(attachments=[new_file], view=view)
            except ValueError:
                await interaction.followup.send("Unable to retrieve that match.", ephemeral=True)

        view = MatchSelectorView(
            all_matches=match_list,
            current_match_id=first_id,
            on_match_select=on_match_select,
        )

        sent = await send_msg(
            ctx,
            file=file,
            view=view,
            ephemeral=ctx.interaction is not None,
        )
        view.message = sent


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VMatch(bot))
