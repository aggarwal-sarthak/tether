# from __future__ import annotations

# import asyncio
# import io
# from collections import defaultdict
# from typing import Any

# import aiohttp
# import discord
# from discord.ext import commands
# from PIL import Image, ImageDraw, ImageFilter, ImageFont

# from src.core.embed.factory import request_embed
# from src.core.utils.riot import resolve_riot_id
# from src.core.utils.send import send_msg

# ICON_SIZE = 40
# ICON_PADDING = 8
# RANK_ICON_SIZE = 36

# FONT_PATH = "src/config/MontserratMedium.ttf"

# BACKGROUND_COLOR = "#0f1923"
# TABLE_HEADER_COLOR = "#1f2c3a"

# TEAM_WIN_COLOR = "#1a4d2e"
# TEAM_LOSS_COLOR = "#4d1a1a"

# TEAM_A_COLORS = {"accent": "#1dc8c0", "even": "#162a34", "odd": "#13232c"}
# TEAM_B_COLORS = {"accent": "#ff4655", "even": "#2a1f2a", "odd": "#241b24"}

# MVP_TINT = "#2a2a10"
# MVP_ACCENT = "#ffd700"
# ACCENT_BAR_W = 5

# SCORE_HEADER_HEIGHT = 160
# TABLE_HEADER_HEIGHT = 60
# TEAM_HEADER_HEIGHT = 60
# ROW_HEIGHT = 70
# PADDING = 80
# WIDTH = 1900

# COLUMN_DEFS = [
#     {"key": "player", "label": "Player", "width": 450, "align": "left"},
#     {"key": "rank", "label": "Rank", "width": 60, "align": "center"},
#     {"key": "acs", "label": "ACS", "width": 120, "align": "center"},
#     {"key": "k", "label": "K", "width": 80, "align": "center"},
#     {"key": "d", "label": "D", "width": 80, "align": "center"},
#     {"key": "a", "label": "A", "width": 80, "align": "center"},
#     {"key": "pm", "label": "+/-", "width": 110, "align": "center"},
#     {"key": "kd", "label": "K/D", "width": 110, "align": "center"},
#     {"key": "adr", "label": "ADR", "width": 120, "align": "center"},
#     {"key": "hs", "label": "HS%", "width": 100, "align": "center"},
#     {"key": "fk", "label": "FK", "width": 80, "align": "center"},
#     {"key": "fd", "label": "FD", "width": 80, "align": "center"},
#     {"key": "mk", "label": "MK", "width": 80, "align": "center"},
# ]


# def _column_positions() -> list[int]:
#     positions, x = [], PADDING
#     for col in COLUMN_DEFS:
#         positions.append(x)
#         x += col["width"]
#     return positions


# COLUMN_POSITIONS = _column_positions()


# def _load_font(cache: dict[int, ImageFont.FreeTypeFont], size: int) -> ImageFont.FreeTypeFont:
#     if size not in cache:
#         cache[size] = ImageFont.truetype(FONT_PATH, size)
#     return cache[size]


# def _center_y(cell_top: int, cell_height: int, bbox: tuple) -> float:
#     return cell_top + (cell_height - (bbox[3] - bbox[1])) / 2 - bbox[1]


# def _draw_cell(
#     draw: ImageDraw.ImageDraw,
#     x: int,
#     width: int,
#     cell_top: int,
#     cell_height: int,
#     text: str,
#     align: str,
#     font: ImageFont.FreeTypeFont,
#     fill: str,
# ) -> None:
#     bbox = draw.textbbox((0, 0), text, font=font)
#     text_width = bbox[2] - bbox[0]
#     if align == "center":
#         tx = x + (width - text_width) / 2
#     elif align == "right":
#         tx = x + width - text_width - 12
#     else:
#         tx = x + 12
#     draw.text((tx, _center_y(cell_top, cell_height, bbox)), text, font=font, fill=fill)


# def _draw_text_with_fallback(
#     draw: ImageDraw.ImageDraw,
#     pos: tuple[float, float],
#     text: str,
#     fonts: list[ImageFont.FreeTypeFont],
#     fill: str,
# ) -> None:
#     x, y = pos
#     for char in text:
#         font = fonts[0]
#         for f in fonts:
#             try:
#                 if f.getmask(char).getbbox() is not None:
#                     font = f
#                     break
#             except Exception:
#                 continue
#         draw.text((x, y), char, font=font, fill=fill)
#         bbox = draw.textbbox((0, 0), char, font=font)
#         x += bbox[2] - bbox[0]


# def _measure_text_width(
#     draw: ImageDraw.ImageDraw,
#     text: str,
#     fonts: list[ImageFont.FreeTypeFont],
# ) -> int:
#     def char_width(ch: str) -> int:
#         font = next((f for f in fonts if f.getmask(ch).getbbox()), fonts[0])
#         bb = draw.textbbox((0, 0), ch, font=font)
#         return bb[2] - bb[0]

#     return sum(char_width(ch) for ch in text)


# def _draw_agent_icon(
#     image: Image.Image,
#     x: int,
#     cell_top: int,
#     cell_height: int,
#     agent_id: str | None,
#     icon_map: dict[str, Image.Image],
# ) -> int:
#     if not agent_id or agent_id not in icon_map:
#         return x
#     icon = icon_map[agent_id]
#     icon_y = cell_top + (cell_height - ICON_SIZE) // 2
#     image.paste(icon, (x, icon_y), icon)
#     return x + ICON_SIZE + ICON_PADDING


# def _draw_rank_icon(
#     image: Image.Image,
#     x: int,
#     width: int,
#     cell_top: int,
#     cell_height: int,
#     rank_icon: Image.Image | None,
# ) -> None:
#     if not rank_icon:
#         return
#     icon_x = x + (width - RANK_ICON_SIZE) // 2
#     icon_y = cell_top + (cell_height - RANK_ICON_SIZE) // 2
#     image.paste(rank_icon, (icon_x, icon_y), rank_icon)


# def _draw_player_cell(
#     draw: ImageDraw.ImageDraw,
#     image: Image.Image,
#     x: float,
#     cell_top: int,
#     cell_height: int,
#     name: str,
#     tag: str,
#     agent_id: str | None,
#     icon_map: dict[str, Image.Image],
#     font_name: ImageFont.FreeTypeFont,
#     font_tag: ImageFont.FreeTypeFont,
#     fonts_fallback: list[ImageFont.FreeTypeFont],
#     is_mvp: bool = False,
# ) -> None:
#     text_x = _draw_agent_icon(image, int(x), cell_top, cell_height, agent_id, icon_map)

#     name_color = MVP_ACCENT if is_mvp else "white"
#     bbox = draw.textbbox((0, 0), name, font=font_name)
#     ty = _center_y(cell_top, cell_height, bbox)
#     _draw_text_with_fallback(draw, (text_x, ty), name, fonts_fallback, fill=name_color)

#     name_width = _measure_text_width(draw, name, fonts_fallback)
#     tag_text = f"#{tag}"
#     tag_bbox = draw.textbbox((0, 0), tag_text, font=font_tag)
#     tag_w = tag_bbox[2] - tag_bbox[0]
#     tag_h = tag_bbox[3] - tag_bbox[1]

#     px, py = 6, 4
#     tag_x = text_x + name_width + 8
#     tag_y = cell_top + (cell_height - tag_h) / 2 - tag_bbox[1]

#     draw.rounded_rectangle(
#         [(tag_x - px, tag_y + tag_bbox[1] - py), (tag_x + tag_w + px, tag_y + tag_bbox[1] + tag_h + py)],
#         radius=4,
#         fill="#000000",
#     )
#     draw.text((tag_x, tag_y), tag_text, font=font_tag, fill="#aaaaaa")

#     if is_mvp:
#         mvp_text = "MVP"
#         mvp_bbox = draw.textbbox((0, 0), mvp_text, font=font_tag)
#         mvp_w = mvp_bbox[2] - mvp_bbox[0]
#         mvp_h = mvp_bbox[3] - mvp_bbox[1]
#         mvp_x = tag_x + tag_w + px + 12
#         mvp_y = cell_top + (cell_height - mvp_h) / 2 - mvp_bbox[1]
#         mpx, mpy = 6, 3
#         draw.rounded_rectangle(
#             [(mvp_x - mpx, mvp_y + mvp_bbox[1] - mpy), (mvp_x + mvp_w + mpx, mvp_y + mvp_bbox[1] + mvp_h + mpy)],
#             radius=4,
#             fill="#5a4a00",
#         )
#         draw.text((mvp_x, mvp_y), mvp_text, font=font_tag, fill=MVP_ACCENT)


# def _draw_score_header(
#     draw: ImageDraw.ImageDraw,
#     image: Image.Image,
#     map_name: str,
#     map_splash: Image.Image | None,
#     team_a_info: dict[str, Any],
#     team_b_info: dict[str, Any],
#     font_cache: dict[int, ImageFont.FreeTypeFont],
# ) -> int:
#     h = SCORE_HEADER_HEIGHT

#     if map_splash:
#         splash = map_splash.resize((WIDTH, h), Image.LANCZOS).convert("RGB")
#         dark = Image.new("RGB", (WIDTH, h), (0, 0, 0))
#         blended = Image.blend(splash, dark, alpha=0.55)
#         image.paste(blended.filter(ImageFilter.GaussianBlur(radius=3)), (0, 0))
#     else:
#         draw.rectangle([(0, 0), (WIDTH, h)], fill="#0d1117")

#     font_score = _load_font(font_cache, 72)
#     font_label = _load_font(font_cache, 26)
#     font_map = _load_font(font_cache, 22)
#     font_result = _load_font(font_cache, 20)

#     a_won = team_a_info["rounds"]["won"]
#     b_won = team_b_info["rounds"]["won"]
#     a_id = team_a_info["team_id"]
#     b_id = team_b_info["team_id"]
#     a_won_match = team_a_info.get("won", False)
#     b_won_match = team_b_info.get("won", False)

#     cx = WIDTH // 2

#     score_text = f"{a_won}  —  {b_won}"
#     sb = draw.textbbox((0, 0), score_text, font=font_score)
#     sw = sb[2] - sb[0]
#     draw.text((cx - sw // 2, h // 2 - (sb[3] - sb[1]) // 2 - sb[1]), score_text, font=font_score, fill="white")

#     ab = draw.textbbox((0, 0), a_id, font=font_label)
#     aw = ab[2] - ab[0]
#     draw.text((cx - sw // 2 - aw - 40, h // 2 - (ab[3] - ab[1]) // 2 - ab[1]), a_id, font=font_label, fill=TEAM_A_COLORS["accent"])

#     bb_ = draw.textbbox((0, 0), b_id, font=font_label)
#     draw.text((cx + sw // 2 + 40, h // 2 - (bb_[3] - bb_[1]) // 2 - bb_[1]), b_id, font=font_label, fill=TEAM_B_COLORS["accent"])

#     a_result = "WIN" if a_won_match else "LOSS"
#     b_result = "WIN" if b_won_match else "LOSS"
#     a_result_color = "#00ff88" if a_won_match else "#ff4d4d"
#     b_result_color = "#00ff88" if b_won_match else "#ff4d4d"

#     arb = draw.textbbox((0, 0), a_result, font=font_result)
#     draw.text((cx - sw // 2 - (arb[2] - arb[0]) - 40, h // 2 + 28), a_result, font=font_result, fill=a_result_color)

#     brb = draw.textbbox((0, 0), b_result, font=font_result)
#     draw.text((cx + sw // 2 + 40, h // 2 + 28), b_result, font=font_result, fill=b_result_color)

#     map_text = map_name
#     mb = draw.textbbox((0, 0), map_text, font=font_map)
#     mw = mb[2] - mb[0]
#     draw.text((cx - mw // 2, h - 30), map_text, font=font_map, fill="#aaaaaa")

#     draw.line([(PADDING - 20, h - 1), (WIDTH - PADDING + 20, h - 1)], fill="#2a3a4a", width=2)

#     return h


# def _draw_table_header(
#     draw: ImageDraw.ImageDraw,
#     y: int,
#     font: ImageFont.FreeTypeFont,
# ) -> int:
#     draw.rectangle([(PADDING - 20, y), (WIDTH - PADDING + 20, y + TABLE_HEADER_HEIGHT)], fill=TABLE_HEADER_COLOR)
#     for col, x_pos in zip(COLUMN_DEFS, COLUMN_POSITIONS):
#         _draw_cell(draw, x_pos, col["width"], y, TABLE_HEADER_HEIGHT, col["label"], col["align"], font, "#aaaaaa")
#     return y + TABLE_HEADER_HEIGHT


# def _draw_team_header(
#     draw: ImageDraw.ImageDraw,
#     y: int,
#     team_id: str,
#     rounds_won: int,
#     won_match: bool,
#     accent_color: str,
#     font: ImageFont.FreeTypeFont,
#     font_sub: ImageFont.FreeTypeFont,
# ) -> int:
#     bg = TEAM_WIN_COLOR if won_match else TEAM_LOSS_COLOR
#     draw.rectangle([(PADDING - 20, y), (WIDTH - PADDING + 20, y + TEAM_HEADER_HEIGHT)], fill=bg)
#     draw.rectangle([(PADDING - 20, y), (PADDING - 20 + ACCENT_BAR_W, y + TEAM_HEADER_HEIGHT)], fill=accent_color)

#     result_text = "VICTORY" if won_match else "DEFEAT"
#     result_color = "#00ff88" if won_match else "#ff4d4d"

#     label = f"{team_id}  ·  {rounds_won} rounds"
#     lb = draw.textbbox((0, 0), label, font=font)
#     draw.text((PADDING + 20, _center_y(y, TEAM_HEADER_HEIGHT, lb)), label, fill="white", font=font)

#     rb = draw.textbbox((0, 0), result_text, font=font_sub)
#     rw = rb[2] - rb[0]
#     draw.text((WIDTH - PADDING + 20 - rw - 20, _center_y(y, TEAM_HEADER_HEIGHT, rb)), result_text, font=font_sub, fill=result_color)

#     return y + TEAM_HEADER_HEIGHT


# def _draw_team_rows(
#     draw: ImageDraw.ImageDraw,
#     image: Image.Image,
#     y: int,
#     team: list[dict[str, Any]],
#     colors: dict[str, str],
#     icon_map: dict[str, Image.Image],
#     font_row: ImageFont.FreeTypeFont,
#     font_tag: ImageFont.FreeTypeFont,
#     fonts_row: list[ImageFont.FreeTypeFont],
# ) -> int:
#     for i, row in enumerate(team):
#         is_mvp = i == 0
#         bg = MVP_TINT if is_mvp else (colors["even"] if i % 2 == 0 else colors["odd"])
#         draw.rectangle([(PADDING - 20, y), (WIDTH - PADDING + 20, y + ROW_HEIGHT)], fill=bg)
#         draw.rectangle([(PADDING - 20, y), (PADDING - 20 + ACCENT_BAR_W, y + ROW_HEIGHT)], fill=colors["accent"])

#         for col, x_pos in zip(COLUMN_DEFS, COLUMN_POSITIONS):
#             if col["key"] == "player":
#                 _draw_player_cell(
#                     draw,
#                     image,
#                     x_pos + 12,
#                     y,
#                     ROW_HEIGHT,
#                     row["player"],
#                     row["tag"],
#                     row.get("agent_id"),
#                     icon_map,
#                     font_row,
#                     font_tag,
#                     fonts_row,
#                     is_mvp=is_mvp,
#                 )
#                 continue

#             if col["key"] == "rank":
#                 _draw_rank_icon(image, x_pos, col["width"], y, ROW_HEIGHT, row.get("rank_icon"))
#                 continue

#             value = str(row[col["key"]])
#             fill = "white"

#             if col["key"] == "pm":
#                 fill = "#00ff88" if row["pm"] >= 0 else "#ff4d4d"
#             elif col["key"] == "kd":
#                 fill = "#00ff88" if row["kd"] >= 1 else "#ff4d4d"
#             elif col["key"] == "fk":
#                 fill = "#00ff88" if row["fk"] > 0 else "#888888"
#             elif col["key"] == "fd":
#                 fill = "#ff4d4d" if row["fd"] > 0 else "#888888"

#             _draw_cell(draw, x_pos, col["width"], y, ROW_HEIGHT, value, col["align"], font_row, fill)

#         y += ROW_HEIGHT

#     return y


# def _render_scoreboard(
#     team_a: list[dict[str, Any]],
#     team_b: list[dict[str, Any]],
#     team_a_info: dict[str, Any],
#     team_b_info: dict[str, Any],
#     map_name: str,
#     map_splash: Image.Image | None,
#     icon_map: dict[str, Image.Image],
#     font_cache: dict[int, ImageFont.FreeTypeFont],
# ) -> bytes:
#     total_rows = len(team_a) + len(team_b)
#     height = SCORE_HEADER_HEIGHT + TABLE_HEADER_HEIGHT + 2 * TEAM_HEADER_HEIGHT + total_rows * ROW_HEIGHT + 80

#     image = Image.new("RGB", (WIDTH, height), BACKGROUND_COLOR)
#     draw = ImageDraw.Draw(image)

#     font_header = _load_font(font_cache, 28)
#     font_row = _load_font(font_cache, 24)
#     font_tag = _load_font(font_cache, 18)
#     font_result = _load_font(font_cache, 20)
#     fonts_row = [font_row]

#     y = _draw_score_header(draw, image, map_name, map_splash, team_a_info, team_b_info, font_cache)
#     y = _draw_table_header(draw, y, font_header)

#     y = _draw_team_header(
#         draw,
#         y,
#         team_a_info["team_id"],
#         team_a_info["rounds"]["won"],
#         team_a_info.get("won", False),
#         TEAM_A_COLORS["accent"],
#         font_header,
#         font_result,
#     )
#     y = _draw_team_rows(draw, image, y, team_a, TEAM_A_COLORS, icon_map, font_row, font_tag, fonts_row)

#     y = _draw_team_header(
#         draw,
#         y,
#         team_b_info["team_id"],
#         team_b_info["rounds"]["won"],
#         team_b_info.get("won", False),
#         TEAM_B_COLORS["accent"],
#         font_header,
#         font_result,
#     )
#     y = _draw_team_rows(draw, image, y, team_b, TEAM_B_COLORS, icon_map, font_row, font_tag, fonts_row)

#     buffer = io.BytesIO()
#     image.save(buffer, format="PNG")
#     return buffer.getvalue()


# def _compute_extra_stats(kills: list[dict]) -> dict[str, dict[str, int]]:
#     rounds: dict[int, list[dict]] = defaultdict(list)
#     for kill in kills:
#         rounds[kill["round"]].append(kill)

#     fk: dict[str, int] = defaultdict(int)
#     fd: dict[str, int] = defaultdict(int)
#     mk: dict[str, int] = defaultdict(int)

#     for round_kills in rounds.values():
#         sorted_kills = sorted(round_kills, key=lambda k: k["time_in_round_in_ms"])
#         fk[sorted_kills[0]["killer"]["puuid"]] += 1
#         fd[sorted_kills[0]["victim"]["puuid"]] += 1

#         kills_per_player: dict[str, int] = defaultdict(int)
#         for k in round_kills:
#             kills_per_player[k["killer"]["puuid"]] += 1
#         for puuid, count in kills_per_player.items():
#             if count >= 2:
#                 mk[puuid] += 1

#     return {"fk": fk, "fd": fd, "mk": mk}


# def _extract_scoreboard(
#     match_data: dict[str, Any],
#     rank_icon_map: dict[int, Image.Image],
# ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
#     players = match_data.get("players", [])
#     teams = match_data.get("teams", [])

#     if len(teams) < 2:
#         return [], [], {}, {}

#     team_a_info, team_b_info = teams[0], teams[1]
#     team_a_id = team_a_info["team_id"]
#     total_rounds = team_a_info["rounds"]["won"] + team_a_info["rounds"]["lost"]
#     extra = _compute_extra_stats(match_data.get("kills", []))

#     team_a: list[dict[str, Any]] = []
#     team_b: list[dict[str, Any]] = []

#     for p in players:
#         stats = p.get("stats", {})
#         damage = stats.get("damage", {})
#         puuid = p.get("puuid", "")

#         k = stats.get("kills", 0)
#         d = stats.get("deaths", 0)
#         a = stats.get("assists", 0)

#         total_shots = stats.get("bodyshots", 0) + stats.get("headshots", 0) + stats.get("legshots", 0)
#         hs = round(stats.get("headshots", 0) / total_shots * 100, 1) if total_shots else 0
#         acs = round(stats.get("score", 0) / total_rounds) if total_rounds else 0
#         adr = round(damage.get("dealt", 0) / total_rounds, 1) if total_rounds else 0

#         tier = p.get("tier", {})
#         tier_id = tier.get("id", 0) if isinstance(tier, dict) else 0

#         entry = {
#             "player": p.get("name"),
#             "tag": p.get("tag"),
#             "agent_id": p.get("agent", {}).get("id"),
#             "rank_icon": rank_icon_map.get(tier_id),
#             "acs": acs,
#             "k": k,
#             "d": d,
#             "a": a,
#             "pm": k - d,
#             "kd": round(k / d, 2) if d else k,
#             "adr": adr,
#             "hs": f"{hs}%",
#             "fk": extra["fk"].get(puuid, 0),
#             "fd": extra["fd"].get(puuid, 0),
#             "mk": extra["mk"].get(puuid, 0),
#         }

#         if p["team_id"] == team_a_id:
#             team_a.append(entry)
#         else:
#             team_b.append(entry)

#     team_a.sort(key=lambda x: (x["acs"], x["k"]), reverse=True)
#     team_b.sort(key=lambda x: (x["acs"], x["k"]), reverse=True)

#     return team_a, team_b, team_a_info, team_b_info


# async def _fetch_image(
#     session: aiohttp.ClientSession,
#     url: str,
#     size: tuple[int, int] | None = None,
# ) -> Image.Image | None:
#     try:
#         async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
#             data = await resp.read()
#             img = Image.open(io.BytesIO(data)).convert("RGBA")
#             return img.resize(size, Image.LANCZOS) if size else img
#     except Exception:
#         return None


# async def _build_agent_icon_map(agents: list[dict[str, Any]]) -> dict[str, Image.Image]:
#     valid = [a for a in agents if a.get("uuid") and a.get("displayIconSmall")]
#     async with aiohttp.ClientSession() as session:
#         results = await asyncio.gather(*[_fetch_image(session, a["displayIconSmall"], (ICON_SIZE, ICON_SIZE)) for a in valid])
#     return {a["uuid"]: img for a, img in zip(valid, results) if img is not None}


# async def _build_rank_icon_map(rank_map: dict[int, str]) -> dict[int, Image.Image]:
#     items = list(rank_map.items())
#     async with aiohttp.ClientSession() as session:
#         results = await asyncio.gather(*[_fetch_image(session, url, (RANK_ICON_SIZE, RANK_ICON_SIZE)) for _, url in items])
#     return {tier: img for (tier, _), img in zip(items, results) if img is not None}


# async def _fetch_map_splash(map_id: str) -> Image.Image | None:
#     url = f"https://media.valorant-api.com/maps/{map_id}/splash.png"
#     async with aiohttp.ClientSession() as session:
#         return await _fetch_image(session, url)


# class Match(commands.Cog):
#     def __init__(self, bot: commands.Bot) -> None:
#         self.bot = bot
#         self._font_cache: dict[int, ImageFont.FreeTypeFont] = {}

#     @property
#     def henrik(self) -> Any:
#         return self.bot.henrik

#     @property
#     def valorant_api(self) -> Any:
#         return self.bot.valorant_api

#     @property
#     def users(self) -> Any:
#         return self.bot.mongo.db["users"]

#     async def _get_icon_map(self) -> dict[str, Image.Image]:
#         if not hasattr(self.bot, "_agent_icon_cache"):
#             agents = await self.valorant_api.get_agents()
#             self.bot._agent_icon_cache = await _build_agent_icon_map(agents)
#         return self.bot._agent_icon_cache

#     async def _get_rank_icon_map(self) -> dict[int, Image.Image]:
#         if not hasattr(self.bot, "_rank_icon_cache"):
#             rank_map = await self.valorant_api.get_rank_map()
#             self.bot._rank_icon_cache = await _build_rank_icon_map(rank_map)
#         return self.bot._rank_icon_cache

#     async def _resolve_account(self, ctx: commands.Context, riot: str | None) -> dict[str, Any] | None:
#         if not riot:
#             user = await self.users.find_one({"_id": ctx.author.id}, {"valorant": 1})
#             valorant = user.get("valorant") if user else None

#             if not valorant or not valorant.get("puuid"):
#                 embed = request_embed(ctx=ctx, title="No Account Linked", description="Link an account using `vaccount set`.")
#                 await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
#                 return None

#             return await self.henrik.get_account_by_puuid(valorant["puuid"])

#         parsed = await resolve_riot_id(ctx, riot)
#         if parsed is None:
#             return None

#         riot_name, riot_tag = parsed
#         return await self.henrik.get_account(riot_name, riot_tag)

#     @commands.hybrid_command(name="match", description="Show latest match scoreboard")
#     async def match(self, ctx: commands.Context, riot: str | None = None) -> None:
#         if ctx.interaction:
#             await ctx.interaction.response.defer(thinking=True, ephemeral=True)

#         account = await self._resolve_account(ctx, riot)

#         if not account or not account.get("data"):
#             embed = request_embed(ctx=ctx, title="Account Not Found", description="Account does not exist or profile is private.")
#             await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
#             return

#         data = account["data"]
#         region, name, tag = data["region"], data["name"], data["tag"]

#         matches = await self.henrik.get_stored_matches(region, name, tag)
#         match_list = matches.get("data") or []

#         if not match_list:
#             embed = request_embed(ctx=ctx, title="No Matches Found", description="No recent matches available.")
#             await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
#             return

#         match_details = await self.henrik.get_match_details(region, match_list[0]["meta"]["id"])
#         match_data = match_details.get("data")

#         if not match_data:
#             embed = request_embed(ctx=ctx, title="Match Not Found", description="Unable to retrieve match details.")
#             await send_msg(ctx, embed=embed, ephemeral=ctx.interaction is not None)
#             return

#         map_id = match_data["metadata"]["map"].get("id", "")
#         icon_map, rank_icon_map, map_splash = await asyncio.gather(
#             self._get_icon_map(),
#             self._get_rank_icon_map(),
#             _fetch_map_splash(map_id),
#         )

#         team_a, team_b, team_a_info, team_b_info = _extract_scoreboard(match_data, rank_icon_map)

#         image_bytes = await asyncio.get_running_loop().run_in_executor(
#             None,
#             _render_scoreboard,
#             team_a,
#             team_b,
#             team_a_info,
#             team_b_info,
#             match_data["metadata"]["map"]["name"],
#             map_splash,
#             icon_map,
#             self._font_cache,
#         )

#         await send_msg(
#             ctx,
#             file=discord.File(io.BytesIO(image_bytes), filename="scoreboard.png"),
#             ephemeral=ctx.interaction is not None,
#         )


# async def setup(bot: commands.Bot) -> None:
#     await bot.add_cog(Match(bot))


from __future__ import annotations

import asyncio
import io
from collections import defaultdict
from typing import Any

import aiohttp
import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from src.core.embed.factory import request_embed
from src.core.utils.riot import resolve_riot_id
from src.core.utils.send import send_msg
from src.core.views.matches import MatchSelectorView

ICON_SIZE = 40
ICON_PADDING = 8
RANK_ICON_SIZE = 36

FONT_PATH = "src/config/MontserratMedium.ttf"

BACKGROUND_COLOR = "#0f1923"
TABLE_HEADER_COLOR = "#1f2c3a"

TEAM_WIN_COLOR = "#1a4d2e"
TEAM_LOSS_COLOR = "#4d1a1a"

TEAM_A_COLORS = {"accent": "#1dc8c0", "even": "#162a34", "odd": "#13232c"}
TEAM_B_COLORS = {"accent": "#ff4655", "even": "#2a1f2a", "odd": "#241b24"}

MVP_TINT = "#2a2a10"
MVP_ACCENT = "#ffd700"
ACCENT_BAR_W = 5

SCORE_HEADER_HEIGHT = 160
TABLE_HEADER_HEIGHT = 60
TEAM_HEADER_HEIGHT = 60
ROW_HEIGHT = 70
PADDING = 80
WIDTH = 1900

COLUMN_DEFS = [
    {"key": "player", "label": "Player", "width": 450, "align": "left"},
    {"key": "rank", "label": "Rank", "width": 60, "align": "center"},
    {"key": "acs", "label": "ACS", "width": 120, "align": "center"},
    {"key": "k", "label": "K", "width": 80, "align": "center"},
    {"key": "d", "label": "D", "width": 80, "align": "center"},
    {"key": "a", "label": "A", "width": 80, "align": "center"},
    {"key": "pm", "label": "+/-", "width": 110, "align": "center"},
    {"key": "kd", "label": "K/D", "width": 110, "align": "center"},
    {"key": "adr", "label": "ADR", "width": 120, "align": "center"},
    {"key": "hs", "label": "HS%", "width": 100, "align": "center"},
    {"key": "fk", "label": "FK", "width": 80, "align": "center"},
    {"key": "fd", "label": "FD", "width": 80, "align": "center"},
    {"key": "mk", "label": "MK", "width": 80, "align": "center"},
]


def _column_positions() -> list[int]:
    positions, x = [], PADDING
    for col in COLUMN_DEFS:
        positions.append(x)
        x += col["width"]
    return positions


COLUMN_POSITIONS = _column_positions()


def _load_font(cache: dict[int, ImageFont.FreeTypeFont], size: int) -> ImageFont.FreeTypeFont:
    if size not in cache:
        cache[size] = ImageFont.truetype(FONT_PATH, size)
    return cache[size]


def _center_y(cell_top: int, cell_height: int, bbox: tuple) -> float:
    return cell_top + (cell_height - (bbox[3] - bbox[1])) / 2 - bbox[1]


def _draw_cell(
    draw: ImageDraw.ImageDraw,
    x: int,
    width: int,
    cell_top: int,
    cell_height: int,
    text: str,
    align: str,
    font: ImageFont.FreeTypeFont,
    fill: str,
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    if align == "center":
        tx = x + (width - text_width) / 2
    elif align == "right":
        tx = x + width - text_width - 12
    else:
        tx = x + 12
    draw.text((tx, _center_y(cell_top, cell_height, bbox)), text, font=font, fill=fill)


def _draw_text_with_fallback(
    draw: ImageDraw.ImageDraw,
    pos: tuple[float, float],
    text: str,
    fonts: list[ImageFont.FreeTypeFont],
    fill: str,
) -> None:
    x, y = pos
    for char in text:
        font = fonts[0]
        for f in fonts:
            try:
                if f.getmask(char).getbbox() is not None:
                    font = f
                    break
            except Exception:
                continue
        draw.text((x, y), char, font=font, fill=fill)
        bbox = draw.textbbox((0, 0), char, font=font)
        x += bbox[2] - bbox[0]


def _measure_text_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    fonts: list[ImageFont.FreeTypeFont],
) -> int:
    def char_width(ch: str) -> int:
        font = next((f for f in fonts if f.getmask(ch).getbbox()), fonts[0])
        bb = draw.textbbox((0, 0), ch, font=font)
        return bb[2] - bb[0]

    return sum(char_width(ch) for ch in text)


def _draw_agent_icon(
    image: Image.Image,
    x: int,
    cell_top: int,
    cell_height: int,
    agent_id: str | None,
    icon_map: dict[str, Image.Image],
) -> int:
    if not agent_id or agent_id not in icon_map:
        return x
    icon = icon_map[agent_id]
    icon_y = cell_top + (cell_height - ICON_SIZE) // 2
    image.paste(icon, (x, icon_y), icon)
    return x + ICON_SIZE + ICON_PADDING


def _draw_rank_icon(
    image: Image.Image,
    x: int,
    width: int,
    cell_top: int,
    cell_height: int,
    rank_icon: Image.Image | None,
) -> None:
    if not rank_icon:
        return
    icon_x = x + (width - RANK_ICON_SIZE) // 2
    icon_y = cell_top + (cell_height - RANK_ICON_SIZE) // 2
    image.paste(rank_icon, (icon_x, icon_y), rank_icon)


def _draw_player_cell(
    draw: ImageDraw.ImageDraw,
    image: Image.Image,
    x: float,
    cell_top: int,
    cell_height: int,
    name: str,
    tag: str,
    agent_id: str | None,
    icon_map: dict[str, Image.Image],
    font_name: ImageFont.FreeTypeFont,
    font_tag: ImageFont.FreeTypeFont,
    fonts_fallback: list[ImageFont.FreeTypeFont],
    is_mvp: bool = False,
) -> None:
    text_x = _draw_agent_icon(image, int(x), cell_top, cell_height, agent_id, icon_map)

    name_color = MVP_ACCENT if is_mvp else "white"
    bbox = draw.textbbox((0, 0), name, font=font_name)
    ty = _center_y(cell_top, cell_height, bbox)
    _draw_text_with_fallback(draw, (text_x, ty), name, fonts_fallback, fill=name_color)

    name_width = _measure_text_width(draw, name, fonts_fallback)
    tag_text = f"#{tag}"
    tag_bbox = draw.textbbox((0, 0), tag_text, font=font_tag)
    tag_w = tag_bbox[2] - tag_bbox[0]
    tag_h = tag_bbox[3] - tag_bbox[1]

    px, py = 6, 4
    tag_x = text_x + name_width + 8
    tag_y = cell_top + (cell_height - tag_h) / 2 - tag_bbox[1]

    draw.rounded_rectangle(
        [(tag_x - px, tag_y + tag_bbox[1] - py), (tag_x + tag_w + px, tag_y + tag_bbox[1] + tag_h + py)],
        radius=4,
        fill="#000000",
    )
    draw.text((tag_x, tag_y), tag_text, font=font_tag, fill="#aaaaaa")

    if is_mvp:
        mvp_text = "MVP"
        mvp_bbox = draw.textbbox((0, 0), mvp_text, font=font_tag)
        mvp_w = mvp_bbox[2] - mvp_bbox[0]
        mvp_h = mvp_bbox[3] - mvp_bbox[1]
        mvp_x = tag_x + tag_w + px + 12
        mvp_y = cell_top + (cell_height - mvp_h) / 2 - mvp_bbox[1]
        mpx, mpy = 6, 3
        draw.rounded_rectangle(
            [(mvp_x - mpx, mvp_y + mvp_bbox[1] - mpy), (mvp_x + mvp_w + mpx, mvp_y + mvp_bbox[1] + mvp_h + mpy)],
            radius=4,
            fill="#5a4a00",
        )
        draw.text((mvp_x, mvp_y), mvp_text, font=font_tag, fill=MVP_ACCENT)


def _draw_score_header(
    draw: ImageDraw.ImageDraw,
    image: Image.Image,
    map_name: str,
    map_splash: Image.Image | None,
    team_a_info: dict[str, Any],
    team_b_info: dict[str, Any],
    font_cache: dict[int, ImageFont.FreeTypeFont],
) -> int:
    h = SCORE_HEADER_HEIGHT

    if map_splash:
        splash = map_splash.resize((WIDTH, h), Image.LANCZOS).convert("RGB")
        dark = Image.new("RGB", (WIDTH, h), (0, 0, 0))
        blended = Image.blend(splash, dark, alpha=0.55)
        image.paste(blended.filter(ImageFilter.GaussianBlur(radius=3)), (0, 0))
    else:
        draw.rectangle([(0, 0), (WIDTH, h)], fill="#0d1117")

    font_score = _load_font(font_cache, 72)
    font_label = _load_font(font_cache, 26)
    font_map = _load_font(font_cache, 22)
    font_result = _load_font(font_cache, 20)

    a_won = team_a_info["rounds"]["won"]
    b_won = team_b_info["rounds"]["won"]
    a_id = team_a_info["team_id"]
    b_id = team_b_info["team_id"]
    a_won_match = team_a_info.get("won", False)
    b_won_match = team_b_info.get("won", False)

    cx = WIDTH // 2

    score_text = f"{a_won}  —  {b_won}"
    sb = draw.textbbox((0, 0), score_text, font=font_score)
    sw = sb[2] - sb[0]
    draw.text((cx - sw // 2, h // 2 - (sb[3] - sb[1]) // 2 - sb[1]), score_text, font=font_score, fill="white")

    ab = draw.textbbox((0, 0), a_id, font=font_label)
    aw = ab[2] - ab[0]
    draw.text((cx - sw // 2 - aw - 40, h // 2 - (ab[3] - ab[1]) // 2 - ab[1]), a_id, font=font_label, fill=TEAM_A_COLORS["accent"])

    bb_ = draw.textbbox((0, 0), b_id, font=font_label)
    draw.text((cx + sw // 2 + 40, h // 2 - (bb_[3] - bb_[1]) // 2 - bb_[1]), b_id, font=font_label, fill=TEAM_B_COLORS["accent"])

    a_result = "WIN" if a_won_match else "LOSS"
    b_result = "WIN" if b_won_match else "LOSS"
    a_result_color = "#00ff88" if a_won_match else "#ff4d4d"
    b_result_color = "#00ff88" if b_won_match else "#ff4d4d"

    arb = draw.textbbox((0, 0), a_result, font=font_result)
    draw.text((cx - sw // 2 - (arb[2] - arb[0]) - 40, h // 2 + 28), a_result, font=font_result, fill=a_result_color)

    brb = draw.textbbox((0, 0), b_result, font=font_result)
    draw.text((cx + sw // 2 + 40, h // 2 + 28), b_result, font=font_result, fill=b_result_color)

    map_text = map_name
    mb = draw.textbbox((0, 0), map_text, font=font_map)
    mw = mb[2] - mb[0]
    draw.text((cx - mw // 2, h - 30), map_text, font=font_map, fill="#aaaaaa")

    draw.line([(PADDING - 20, h - 1), (WIDTH - PADDING + 20, h - 1)], fill="#2a3a4a", width=2)

    return h


def _draw_table_header(
    draw: ImageDraw.ImageDraw,
    y: int,
    font: ImageFont.FreeTypeFont,
) -> int:
    draw.rectangle([(PADDING - 20, y), (WIDTH - PADDING + 20, y + TABLE_HEADER_HEIGHT)], fill=TABLE_HEADER_COLOR)
    for col, x_pos in zip(COLUMN_DEFS, COLUMN_POSITIONS):
        _draw_cell(draw, x_pos, col["width"], y, TABLE_HEADER_HEIGHT, col["label"], col["align"], font, "#aaaaaa")
    return y + TABLE_HEADER_HEIGHT


def _draw_team_header(
    draw: ImageDraw.ImageDraw,
    y: int,
    team_id: str,
    rounds_won: int,
    won_match: bool,
    accent_color: str,
    font: ImageFont.FreeTypeFont,
    font_sub: ImageFont.FreeTypeFont,
) -> int:
    bg = TEAM_WIN_COLOR if won_match else TEAM_LOSS_COLOR
    draw.rectangle([(PADDING - 20, y), (WIDTH - PADDING + 20, y + TEAM_HEADER_HEIGHT)], fill=bg)
    draw.rectangle([(PADDING - 20, y), (PADDING - 20 + ACCENT_BAR_W, y + TEAM_HEADER_HEIGHT)], fill=accent_color)

    result_text = "VICTORY" if won_match else "DEFEAT"
    result_color = "#00ff88" if won_match else "#ff4d4d"

    label = f"{team_id}  ·  {rounds_won} rounds"
    lb = draw.textbbox((0, 0), label, font=font)
    draw.text((PADDING + 20, _center_y(y, TEAM_HEADER_HEIGHT, lb)), label, fill="white", font=font)

    rb = draw.textbbox((0, 0), result_text, font=font_sub)
    rw = rb[2] - rb[0]
    draw.text((WIDTH - PADDING + 20 - rw - 20, _center_y(y, TEAM_HEADER_HEIGHT, rb)), result_text, font=font_sub, fill=result_color)

    return y + TEAM_HEADER_HEIGHT


def _draw_team_rows(
    draw: ImageDraw.ImageDraw,
    image: Image.Image,
    y: int,
    team: list[dict[str, Any]],
    colors: dict[str, str],
    icon_map: dict[str, Image.Image],
    font_row: ImageFont.FreeTypeFont,
    font_tag: ImageFont.FreeTypeFont,
    fonts_row: list[ImageFont.FreeTypeFont],
) -> int:
    for i, row in enumerate(team):
        is_mvp = i == 0
        bg = MVP_TINT if is_mvp else (colors["even"] if i % 2 == 0 else colors["odd"])
        draw.rectangle([(PADDING - 20, y), (WIDTH - PADDING + 20, y + ROW_HEIGHT)], fill=bg)
        draw.rectangle([(PADDING - 20, y), (PADDING - 20 + ACCENT_BAR_W, y + ROW_HEIGHT)], fill=colors["accent"])

        for col, x_pos in zip(COLUMN_DEFS, COLUMN_POSITIONS):
            if col["key"] == "player":
                _draw_player_cell(
                    draw,
                    image,
                    x_pos + 12,
                    y,
                    ROW_HEIGHT,
                    row["player"],
                    row["tag"],
                    row.get("agent_id"),
                    icon_map,
                    font_row,
                    font_tag,
                    fonts_row,
                    is_mvp=is_mvp,
                )
                continue

            if col["key"] == "rank":
                _draw_rank_icon(image, x_pos, col["width"], y, ROW_HEIGHT, row.get("rank_icon"))
                continue

            value = str(row[col["key"]])
            fill = "white"

            if col["key"] == "pm":
                fill = "#00ff88" if row["pm"] >= 0 else "#ff4d4d"
            elif col["key"] == "kd":
                fill = "#00ff88" if row["kd"] >= 1 else "#ff4d4d"
            elif col["key"] == "fk":
                fill = "#00ff88" if row["fk"] > 0 else "#888888"
            elif col["key"] == "fd":
                fill = "#ff4d4d" if row["fd"] > 0 else "#888888"

            _draw_cell(draw, x_pos, col["width"], y, ROW_HEIGHT, value, col["align"], font_row, fill)

        y += ROW_HEIGHT

    return y


def _render_scoreboard(
    team_a: list[dict[str, Any]],
    team_b: list[dict[str, Any]],
    team_a_info: dict[str, Any],
    team_b_info: dict[str, Any],
    map_name: str,
    map_splash: Image.Image | None,
    icon_map: dict[str, Image.Image],
    font_cache: dict[int, ImageFont.FreeTypeFont],
) -> bytes:
    total_rows = len(team_a) + len(team_b)
    height = SCORE_HEADER_HEIGHT + TABLE_HEADER_HEIGHT + 2 * TEAM_HEADER_HEIGHT + total_rows * ROW_HEIGHT + 80

    image = Image.new("RGB", (WIDTH, height), BACKGROUND_COLOR)
    draw = ImageDraw.Draw(image)

    font_header = _load_font(font_cache, 28)
    font_row = _load_font(font_cache, 24)
    font_tag = _load_font(font_cache, 18)
    font_result = _load_font(font_cache, 20)
    fonts_row = [font_row]

    y = _draw_score_header(draw, image, map_name, map_splash, team_a_info, team_b_info, font_cache)
    y = _draw_table_header(draw, y, font_header)

    y = _draw_team_header(
        draw,
        y,
        team_a_info["team_id"],
        team_a_info["rounds"]["won"],
        team_a_info.get("won", False),
        TEAM_A_COLORS["accent"],
        font_header,
        font_result,
    )
    y = _draw_team_rows(draw, image, y, team_a, TEAM_A_COLORS, icon_map, font_row, font_tag, fonts_row)

    y = _draw_team_header(
        draw,
        y,
        team_b_info["team_id"],
        team_b_info["rounds"]["won"],
        team_b_info.get("won", False),
        TEAM_B_COLORS["accent"],
        font_header,
        font_result,
    )
    y = _draw_team_rows(draw, image, y, team_b, TEAM_B_COLORS, icon_map, font_row, font_tag, fonts_row)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _compute_extra_stats(kills: list[dict]) -> dict[str, dict[str, int]]:
    rounds: dict[int, list[dict]] = defaultdict(list)
    for kill in kills:
        rounds[kill["round"]].append(kill)

    fk: dict[str, int] = defaultdict(int)
    fd: dict[str, int] = defaultdict(int)
    mk: dict[str, int] = defaultdict(int)

    for round_kills in rounds.values():
        sorted_kills = sorted(round_kills, key=lambda k: k["time_in_round_in_ms"])
        fk[sorted_kills[0]["killer"]["puuid"]] += 1
        fd[sorted_kills[0]["victim"]["puuid"]] += 1

        kills_per_player: dict[str, int] = defaultdict(int)
        for k in round_kills:
            kills_per_player[k["killer"]["puuid"]] += 1
        for puuid, count in kills_per_player.items():
            if count >= 2:
                mk[puuid] += 1

    return {"fk": fk, "fd": fd, "mk": mk}


def _extract_scoreboard(
    match_data: dict[str, Any],
    rank_icon_map: dict[int, Image.Image],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    players = match_data.get("players", [])
    teams = match_data.get("teams", [])

    if len(teams) < 2:
        return [], [], {}, {}

    team_a_info, team_b_info = teams[0], teams[1]
    team_a_id = team_a_info["team_id"]
    total_rounds = team_a_info["rounds"]["won"] + team_a_info["rounds"]["lost"]
    extra = _compute_extra_stats(match_data.get("kills", []))

    team_a: list[dict[str, Any]] = []
    team_b: list[dict[str, Any]] = []

    for p in players:
        stats = p.get("stats", {})
        damage = stats.get("damage", {})
        puuid = p.get("puuid", "")

        k = stats.get("kills", 0)
        d = stats.get("deaths", 0)
        a = stats.get("assists", 0)

        total_shots = stats.get("bodyshots", 0) + stats.get("headshots", 0) + stats.get("legshots", 0)
        hs = round(stats.get("headshots", 0) / total_shots * 100, 1) if total_shots else 0
        acs = round(stats.get("score", 0) / total_rounds) if total_rounds else 0
        adr = round(damage.get("dealt", 0) / total_rounds, 1) if total_rounds else 0

        tier = p.get("tier", {})
        tier_id = tier.get("id", 0) if isinstance(tier, dict) else 0

        entry = {
            "player": p.get("name"),
            "tag": p.get("tag"),
            "agent_id": p.get("agent", {}).get("id"),
            "rank_icon": rank_icon_map.get(tier_id),
            "acs": acs,
            "k": k,
            "d": d,
            "a": a,
            "pm": k - d,
            "kd": round(k / d, 2) if d else k,
            "adr": adr,
            "hs": f"{hs}%",
            "fk": extra["fk"].get(puuid, 0),
            "fd": extra["fd"].get(puuid, 0),
            "mk": extra["mk"].get(puuid, 0),
        }

        if p["team_id"] == team_a_id:
            team_a.append(entry)
        else:
            team_b.append(entry)

    team_a.sort(key=lambda x: (x["acs"], x["k"]), reverse=True)
    team_b.sort(key=lambda x: (x["acs"], x["k"]), reverse=True)

    return team_a, team_b, team_a_info, team_b_info


async def _fetch_image(
    session: aiohttp.ClientSession,
    url: str,
    size: tuple[int, int] | None = None,
) -> Image.Image | None:
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
            data = await resp.read()
            img = Image.open(io.BytesIO(data)).convert("RGBA")
            return img.resize(size, Image.LANCZOS) if size else img
    except Exception:
        return None


async def _build_agent_icon_map(agents: list[dict[str, Any]]) -> dict[str, Image.Image]:
    valid = [a for a in agents if a.get("uuid") and a.get("displayIconSmall")]
    async with aiohttp.ClientSession() as session:
        results = await asyncio.gather(*[_fetch_image(session, a["displayIconSmall"], (ICON_SIZE, ICON_SIZE)) for a in valid])
    return {a["uuid"]: img for a, img in zip(valid, results) if img is not None}


async def _build_rank_icon_map(rank_map: dict[int, str]) -> dict[int, Image.Image]:
    items = list(rank_map.items())
    async with aiohttp.ClientSession() as session:
        results = await asyncio.gather(*[_fetch_image(session, url, (RANK_ICON_SIZE, RANK_ICON_SIZE)) for _, url in items])
    return {tier: img for (tier, _), img in zip(items, results) if img is not None}


async def _fetch_map_splash(map_id: str) -> Image.Image | None:
    url = f"https://media.valorant-api.com/maps/{map_id}/splash.png"
    async with aiohttp.ClientSession() as session:
        return await _fetch_image(session, url)


class Match(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._font_cache: dict[int, ImageFont.FreeTypeFont] = {}

    @property
    def henrik(self) -> Any:
        return self.bot.henrik

    @property
    def valorant_api(self) -> Any:
        return self.bot.valorant_api

    @property
    def users(self) -> Any:
        return self.bot.mongo.db["users"]

    async def _get_icon_map(self) -> dict[str, Image.Image]:
        if not hasattr(self.bot, "_agent_icon_cache"):
            agents = await self.valorant_api.get_agents()
            self.bot._agent_icon_cache = await _build_agent_icon_map(agents)
        return self.bot._agent_icon_cache

    async def _get_rank_icon_map(self) -> dict[int, Image.Image]:
        if not hasattr(self.bot, "_rank_icon_cache"):
            rank_map = await self.valorant_api.get_rank_map()
            self.bot._rank_icon_cache = await _build_rank_icon_map(rank_map)
        return self.bot._rank_icon_cache

    async def _resolve_account(self, ctx: commands.Context, riot: str | None) -> dict[str, Any] | None:
        if not riot:
            user = await self.users.find_one({"_id": ctx.author.id}, {"valorant": 1})
            valorant = user.get("valorant") if user else None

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

    async def _render_match(
        self,
        region: str,
        match_id: str,
    ) -> discord.File:
        match_details = await self.henrik.get_match_details(region, match_id)
        match_data = match_details.get("data")
        if not match_data:
            raise ValueError("Match data unavailable")

        map_id = match_data["metadata"]["map"].get("id", "")
        icon_map, rank_icon_map, map_splash = await asyncio.gather(
            self._get_icon_map(),
            self._get_rank_icon_map(),
            _fetch_map_splash(map_id),
        )

        team_a, team_b, team_a_info, team_b_info = _extract_scoreboard(match_data, rank_icon_map)

        image_bytes = await asyncio.get_running_loop().run_in_executor(
            None,
            _render_scoreboard,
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

    @commands.hybrid_command(name="match", description="Show latest match scoreboard")
    async def match(self, ctx: commands.Context, riot: str | None = None) -> None:
        if ctx.interaction:
            await ctx.interaction.response.defer(thinking=True, ephemeral=True)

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

        await send_msg(
            ctx,
            file=file,
            view=view,
            ephemeral=ctx.interaction is not None,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Match(bot))
