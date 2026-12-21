from __future__ import annotations

import io
from dataclasses import dataclass

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from PIL import Image

BACKGROUND = "#0a0c10"
SURFACE = "#0f1318"
ACCENT = "#00d4ff"
GRID_COLOR = "#1a1f2e"
TEXT_COLOR = "#f0f4ff"
SUBTEXT = "#5a6478"
BORDER = "#1e2433"

MAX_TIER_ID = 27

TIER_COLORS: list[tuple[str, str]] = [
    ("Unrated", "#6b7280"),
    ("Iron", "#6b7a6b"),
    ("Bronze", "#cd9b6b"),
    ("Silver", "#c8d0d0"),
    ("Gold", "#f5d06a"),
    ("Platinum", "#6abfd4"),
    ("Diamond", "#c084e8"),
    ("Ascendant", "#7af0b8"),
    ("Immortal", "#e8507a"),
    ("Radiant", "#fff5a0"),
]

_BAND_GROUPS: list[tuple[int, int, str]] = [
    (0, 1, "#6b7280"),
    (1, 4, "#6b7a6b"),
    (4, 7, "#cd9b6b"),
    (7, 10, "#c8d0d0"),
    (10, 13, "#f5d06a"),
    (13, 16, "#6abfd4"),
    (16, 19, "#c084e8"),
    (19, 22, "#7af0b8"),
    (22, 25, "#e8507a"),
    (25, 28, "#fff5a0"),
]

_TIER_ID_NAMES = [
    "Unrated",
    "Iron 1",
    "Iron 2",
    "Iron 3",
    "Bronze 1",
    "Bronze 2",
    "Bronze 3",
    "Silver 1",
    "Silver 2",
    "Silver 3",
    "Gold 1",
    "Gold 2",
    "Gold 3",
    "Platinum 1",
    "Platinum 2",
    "Platinum 3",
    "Diamond 1",
    "Diamond 2",
    "Diamond 3",
    "Ascendant 1",
    "Ascendant 2",
    "Ascendant 3",
    "Immortal 1",
    "Immortal 2",
    "Immortal 3",
    "Radiant",
]


class NoActDataError(ValueError):
    pass


@dataclass
class TitleInfo:

    player_name: str
    act_count: int
    current_tier: str
    current_rr: int
    delta: int


@dataclass
class PointData:

    x_vals: np.ndarray
    y_vals: np.ndarray
    tier_names: list[str]
    tier_ids: list[int]
    rank_icon_map: dict[int, Image.Image]


def _tier_id_to_rank_value(tier_id: int) -> float:
    if tier_id < 3:
        return 0.0
    if tier_id >= MAX_TIER_ID:
        return float(len(_TIER_ID_NAMES) - 1)
    return float(tier_id - 2)


def _tier_name_for_value(value: float) -> str:
    tier_id = round(value)
    if tier_id <= 0:
        return "Unrated"
    if tier_id >= MAX_TIER_ID:
        return "Radiant"
    if 0 <= tier_id < len(_TIER_ID_NAMES):
        return _TIER_ID_NAMES[tier_id]
    return "Unknown"


def _tier_color(tier_name: str) -> str:
    lower = tier_name.lower()
    for name, color in TIER_COLORS:
        if name.lower() in lower:
            return color
    return "#888888"


def _smooth(
    x: np.ndarray, y: np.ndarray, points: int = 500
) -> tuple[np.ndarray, np.ndarray]:
    if len(x) < 2:
        return x, y
    x_new = np.linspace(x[0], x[-1], points)
    return x_new, np.interp(x_new, x, y)


def _draw_title(fig: plt.Figure, info: TitleInfo) -> None:
    delta_str = (
        (f"+{info.delta}" if info.delta > 0 else str(info.delta))
        if info.delta != 0
        else "-"
    )
    delta_color = (
        "#3ddc84" if info.delta > 0 else ("#f85149" if info.delta < 0 else SUBTEXT)
    )

    tax = fig.add_axes([0, 0.88, 1, 0.12], facecolor=BACKGROUND)
    tax.set_axis_off()
    t = tax.transAxes
    tax.text(
        0.03,
        0.72,
        info.player_name,
        color=TEXT_COLOR,
        fontsize=18,
        fontweight="bold",
        fontfamily="monospace",
        va="center",
        transform=t,
    )
    tax.text(
        0.03,
        0.22,
        f"Competitive Rank History  ·  {info.act_count} acts",
        color=SUBTEXT,
        fontsize=9,
        fontfamily="monospace",
        va="center",
        transform=t,
    )
    tax.text(
        0.97,
        0.72,
        f"{info.current_tier}  ·  {info.current_rr} RR",
        color=TEXT_COLOR,
        fontsize=13,
        fontweight="bold",
        fontfamily="monospace",
        ha="right",
        va="center",
        transform=t,
    )
    tax.text(
        0.97,
        0.22,
        f"{delta_str} tiers across career",
        color=delta_color,
        fontsize=9,
        fontfamily="monospace",
        ha="right",
        va="center",
        transform=t,
    )
    tax.axhline(0.02, color=BORDER, linewidth=1, alpha=0.8)


def _draw_points(ax: plt.Axes, data: PointData) -> None:
    y_min = ax.get_ylim()[0]
    for xi, yi, tname, tid in zip(
        data.x_vals,
        data.y_vals,
        data.tier_names,
        data.tier_ids,
        strict=True,
    ):
        col = _tier_color(tname)
        ax.plot(
            [xi, xi],
            [y_min, yi],
            color=col,
            linewidth=0.7,
            linestyle=(0, (2, 4)),
            alpha=0.22,
            zorder=3,
        )
        ax.scatter(xi, yi, s=420, color=col, alpha=0.08, zorder=9, linewidths=0)
        ax.scatter(xi, yi, s=180, color=col, alpha=0.15, zorder=10, linewidths=0)
        icon = data.rank_icon_map.get(tid)
        if icon is not None:
            img_arr = np.array(icon.convert("RGBA"))
            oi = OffsetImage(img_arr, zoom=0.38)
            oi.image.axes = ax
            ax.add_artist(AnnotationBbox(oi, (xi, yi), frameon=False, zorder=12, pad=0))
        else:
            ax.scatter(
                xi, yi, color=col, s=60, zorder=12, edgecolors="white", linewidths=1.0
            )


def render_rank_graph(
    act_labels: list[str],
    tier_names: list[str],
    tier_ids: list[int],
    rank_icon_map: dict[int, Image.Image],
    player_name: str,
    current_tier: str,
    current_rr: int,
) -> bytes:
    if not act_labels:
        raise NoActDataError

    y_vals = np.array([_tier_id_to_rank_value(t) for t in tier_ids], dtype=float)
    x_vals = np.arange(len(act_labels), dtype=float)
    delta = int(y_vals[-1] - y_vals[0]) if len(y_vals) > 1 else 0

    fig = plt.figure(figsize=(16, 7), facecolor=BACKGROUND, dpi=150)
    _draw_title(
        fig, TitleInfo(player_name, len(act_labels), current_tier, current_rr, delta)
    )

    ax = fig.add_axes([0.07, 0.12, 0.91, 0.74], facecolor=SURFACE)
    for spine in ax.spines.values():
        spine.set_edgecolor(BORDER)
        spine.set_linewidth(1.0)

    y_min = max(0.0, float(y_vals.min()) - 2.5)
    y_max = min(float(MAX_TIER_ID), float(y_vals.max()) + 2.5)
    ax.set_ylim(y_min, y_max)
    ax.set_xlim(-0.6, len(x_vals) - 0.4)

    for band_start, band_end, color in _BAND_GROUPS:
        if band_end >= y_min and band_start <= y_max:
            ax.axhspan(
                max(band_start, y_min),
                min(band_end, y_max),
                alpha=0.055,
                color=color,
                zorder=0,
            )

    for boundary in range(0, MAX_TIER_ID + 1, 3):
        if y_min <= boundary <= y_max:
            ax.axhline(
                boundary,
                color=BORDER,
                linewidth=0.8,
                linestyle="--",
                alpha=0.5,
                zorder=1,
            )

    visible = [v for v in range(0, MAX_TIER_ID + 1, 3) if y_min <= v <= y_max]
    ax.set_yticks(visible)
    ax.set_yticklabels(
        [_tier_name_for_value(v) for v in visible],
        color=SUBTEXT,
        fontsize=7,
        fontfamily="monospace",
    )
    ax.tick_params(axis="y", length=0, pad=6)
    ax.set_xticks(x_vals)
    ax.set_xticklabels(
        act_labels,
        color=SUBTEXT,
        fontsize=8,
        fontfamily="monospace",
        rotation=40,
        ha="right",
    )
    ax.tick_params(axis="x", length=0, pad=4)
    ax.grid(axis="y", color=GRID_COLOR, linewidth=0.5, alpha=0.4, zorder=0)

    x_s, y_s = _smooth(x_vals, y_vals)
    ax.fill_between(x_s, y_min, y_s, alpha=0.12, color=ACCENT, zorder=2)
    for lw, alpha in [(12, 0.03), (7, 0.07), (3.5, 0.25), (1.8, 0.9)]:
        ax.plot(
            x_s,
            y_s,
            color=ACCENT,
            linewidth=lw,
            alpha=alpha,
            zorder=4 + lw,
            solid_capstyle="round",
            solid_joinstyle="round",
        )

    _draw_points(ax, PointData(x_vals, y_vals, tier_names, tier_ids, rank_icon_map))

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=BACKGROUND)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def render_rr_graph(
    map_names: list[str],
    elos: list[int],
    changes: list[int],
    player_name: str,
) -> bytes:
    if not elos:
        raise NoActDataError

    x_vals = np.arange(len(elos), dtype=float)
    y_vals = np.array(elos, dtype=float)

    fig = plt.figure(figsize=(12, 5), facecolor=BACKGROUND, dpi=150)
    net = sum(changes)
    fig.text(0.07, 0.93, player_name, color=TEXT_COLOR, fontsize=16, fontweight="bold", fontfamily="monospace")
    fig.text(
        0.98,
        0.93,
        f"{net:+d} RR over {len(elos)} matches",
        color="#3ddc84" if net >= 0 else "#ff4655",
        fontsize=12,
        fontfamily="monospace",
        ha="right",
    )

    ax = fig.add_axes([0.1, 0.18, 0.88, 0.68], facecolor=SURFACE)
    for spine in ax.spines.values():
        spine.set_edgecolor(BORDER)

    y_min = float(y_vals.min()) - 40
    y_max = float(y_vals.max()) + 40
    ax.set_ylim(y_min, y_max)
    ax.set_xlim(-0.5, len(x_vals) - 0.5)

    boundaries = [b for b in range(0, int(y_max) + 100, 100) if y_min <= b <= y_max]
    for b in boundaries:
        ax.axhline(b, color=BORDER, linewidth=0.8, linestyle="--", alpha=0.6, zorder=1)
    ax.set_yticks(boundaries)
    ax.set_yticklabels(
        [f"Immortal+ {b - 2100} RR" if b >= 2100 else _tier_name_for_value(_tier_id_to_rank_value(b // 100 + 3)) for b in boundaries],
        color=SUBTEXT,
        fontsize=8,
        fontfamily="monospace",
    )
    ax.set_xticks(x_vals)
    ax.set_xticklabels(map_names, color=SUBTEXT, fontsize=8, fontfamily="monospace", rotation=30, ha="right")
    ax.tick_params(length=0)

    ax.plot(x_vals, y_vals, color=ACCENT, linewidth=2, zorder=3)
    for x, y, change in zip(x_vals, y_vals, changes):
        color = "#3ddc84" if change >= 0 else "#ff4655"
        ax.scatter([x], [y], color=color, s=40, zorder=4)
        ax.annotate(f"{change:+d}", (x, y), textcoords="offset points", xytext=(0, 9), ha="center", color=color, fontsize=8, fontfamily="monospace")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=BACKGROUND)
    plt.close(fig)
    buf.seek(0)
    return buf.read()
