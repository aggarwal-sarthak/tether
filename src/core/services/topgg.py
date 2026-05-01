from __future__ import annotations

import logging
from collections import defaultdict
from typing import TYPE_CHECKING

import aiohttp

from src.config.env import BOT_USER_ID, TOPGG_TOKEN
from src.constants.emojis import SYSTEM_EMOJIS

if TYPE_CHECKING:
    from src.core.bot import Tether

log = logging.getLogger(__name__)

_TOPGG_API = "https://top.gg/api/v1"

_CATEGORY_META: dict[str, tuple[str, str]] = {
    "admin": ("⚙️", "i-admin", "Admin"),
    "moderation": ("🛡️", "i-mod", "Moderation"),
    "utility": ("🔧", "i-util", "Utility"),
    "valorant": ("🎮", "i-val", "Valorant"),
    "information": ("ℹ️", "i-info", "Information"),
}

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');
.entity-content__description{font-family:'DM Sans',sans-serif!important;background:#0d0e12!important;color:#e8eaf0!important;padding:0!important;border-radius:12px;overflow:hidden}
.t-hero{background:linear-gradient(135deg,#0d0e12 0%,#111420 60%,#0f1118 100%);border-bottom:1px solid rgba(88,101,242,.25);padding:40px 36px 36px;position:relative;overflow:hidden}
.t-hero::before{content:'';position:absolute;top:-60px;right:-60px;width:280px;height:280px;background:radial-gradient(circle,rgba(88,101,242,.12) 0%,transparent 70%);pointer-events:none}
.t-hero::after{content:'';position:absolute;bottom:-40px;left:-40px;width:200px;height:200px;background:radial-gradient(circle,rgba(114,137,218,.08) 0%,transparent 70%);pointer-events:none}
.t-badge{display:inline-flex;align-items:center;gap:6px;background:rgba(88,101,242,.15);border:1px solid rgba(88,101,242,.35);border-radius:20px;padding:4px 14px;font-size:11px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:#8b9eff;margin-bottom:20px}
.t-dot{width:6px;height:6px;background:#5865f2;border-radius:50%;display:inline-block;animation:tpulse 2s infinite}
@keyframes tpulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.5;transform:scale(.8)}}
.t-title{font-family:'Space Mono',monospace!important;font-size:42px!important;font-weight:700!important;letter-spacing:-1px!important;color:#fff!important;margin:0 0 4px!important;line-height:1.1!important}
.t-title span{color:#5865f2}
.t-sub{font-size:15px;color:#8b90a4;margin:12px 0 28px;max-width:560px;line-height:1.6}
.t-stats{display:flex;gap:0;flex-wrap:nowrap;justify-content:space-between;align-items:center;background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:16px 20px}
.t-stat{display:flex;flex-direction:column;gap:2px;flex:1;align-items:center;text-align:center}
.t-stat-num{font-family:'Space Mono',monospace!important;font-size:20px;font-weight:700;color:#fff}
.t-stat-label{font-size:10px;color:#5a5f75;text-transform:uppercase;letter-spacing:.08em;white-space:nowrap}
.t-divider-v{width:1px;height:32px;background:rgba(255,255,255,.08);flex-shrink:0}
.t-body{padding:36px}
.t-section{margin-bottom:40px}
.t-sec-head{display:flex;align-items:center;gap:12px;margin-bottom:18px}
.t-sec-icon{width:32px;height:32px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:16px;flex-shrink:0}
.i-admin{background:rgba(88,101,242,.18)}.i-mod{background:rgba(237,66,69,.15)}.i-util{background:rgba(59,165,93,.15)}.i-val{background:rgba(255,70,84,.15)}.i-info{background:rgba(114,137,218,.15)}
.t-sec-title{font-family:'Space Mono',monospace!important;font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#fff}
.t-sec-line{flex:1;height:1px;background:rgba(255,255,255,.06)}
.t-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}
.t-card{background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:14px 16px}
.t-card-name{font-size:13px;font-weight:600;color:#7289da;margin-bottom:5px;display:flex;align-items:center;gap:6px}
.t-card-dot{width:5px;height:5px;border-radius:50%;background:#5865f2;display:inline-block;flex-shrink:0}
.t-card-desc{font-size:12px;color:#6b7082;line-height:1.55}
.t-subcmds{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
.t-sub-tag{font-size:10px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1);border-radius:4px;padding:2px 7px;color:#8b90a4}
.t-cta{background:linear-gradient(135deg,rgba(88,101,242,.12),rgba(88,101,242,.06));border:1px solid rgba(88,101,242,.3);border-radius:12px;padding:12px 20px;text-align:center;display:inline-block;width:100%;box-sizing:border-box}
.t-cta p{font-size:13px;color:#5a5f75;margin:0!important;padding:0!important}
.t-cta strong{color:#7289da;font-weight:500}
"""


def _build_commands(bot: "Tether") -> dict[str, list]:
    by_cat: dict[str, list] = defaultdict(list)
    seen: set[str] = set()

    for cmd in bot.walk_commands():
        if cmd.hidden or cmd.parent is not None or cmd.cog is None:
            continue
        module = cmd.cog.__module__
        parts = module.split(".")
        cat = parts[2] if len(parts) >= 3 else "other"
        if cat == "developer":
            continue
        name = cmd.qualified_name
        if name in seen:
            continue
        seen.add(name)

        subs = sorted(c.name for c in cmd.commands) if hasattr(cmd, "commands") else []
        by_cat[cat].append({"name": name, "description": cmd.description or cmd.help or "", "subs": subs})

    for cat in by_cat:
        by_cat[cat].sort(key=lambda c: c["name"])

    return by_cat


def _card_html(cmd: dict) -> str:
    subs_html = ""
    if cmd["subs"]:
        tags = "".join(f'<span class="t-sub-tag">{s}</span>' for s in cmd["subs"])
        subs_html = f'<div class="t-subcmds">{tags}</div>'
    desc = cmd["description"].replace("<", "&lt;").replace(">", "&gt;")
    return (
        f'<div class="t-card">'
        f'<div class="t-card-name"><span class="t-card-dot"></span>{cmd["name"]}</div>'
        f'<div class="t-card-desc">{desc}</div>'
        f"{subs_html}"
        f"</div>"
    )


def _section_html(cat: str, commands: list) -> str:
    icon, css_class, label = _CATEGORY_META.get(cat, ("📦", "i-info", cat.title()))
    cards = "".join(_card_html(c) for c in commands)
    return (
        f'<div class="t-section">'
        f'<div class="t-sec-head">'
        f'<div class="t-sec-icon {css_class}">{icon}</div>'
        f'<div class="t-sec-title">{label}</div>'
        f'<div class="t-sec-line"></div>'
        f"</div>"
        f'<div class="t-grid">{cards}</div>'
        f"</div>"
    )


def build_page_content(bot: "Tether") -> str:
    guild_count = len(bot.guilds)
    member_count = sum(g.member_count or 0 for g in bot.guilds)
    by_cat = _build_commands(bot)
    cmd_count = len({
        c.qualified_name for c in bot.walk_commands()
        if not c.hidden and (c.cog is None or "developer" not in c.cog.__module__)
    })

    member_display = f"{member_count / 1000:.1f}K" if member_count >= 1000 else str(member_count)

    order = ["admin", "moderation", "utility", "valorant", "information"]
    cats = [*[c for c in order if c in by_cat], *[c for c in by_cat if c not in order]]
    sections = "".join(_section_html(cat, by_cat[cat]) for cat in cats)

    return f"""<style>{_CSS}</style>
<div class="t-hero">
  <div class="t-badge"><span class="t-dot"></span> Actively Maintained</div>
  <h1 class="t-title">Tether<span>.</span></h1>
  <p class="t-sub">Server management, moderation, utility tools, and Valorant stats — all wired into one bot. Clean commands, reliable uptime, zero bloat.</p>
  <div class="t-stats">
    <div class="t-stat"><div class="t-stat-num">{cmd_count}+</div><div class="t-stat-label">Commands</div></div>
    <div class="t-divider-v"></div>
    <div class="t-stat"><div class="t-stat-num">{guild_count:,}</div><div class="t-stat-label">Servers</div></div>
    <div class="t-divider-v"></div>
    <div class="t-stat"><div class="t-stat-num">{member_display}</div><div class="t-stat-label">Members</div></div>
    <div class="t-divider-v"></div>
    <div class="t-stat"><div class="t-stat-num">VAL</div><div class="t-stat-label">Analytics</div></div>
  </div>
</div>
<div class="t-body">
{sections}
  <div class="t-cta"><p>Actively maintained and updated. Use <strong>/help</strong> to explore all available commands.</p></div>
</div>"""


async def post_topgg_page(bot: "Tether", session: aiohttp.ClientSession) -> None:
    if not TOPGG_TOKEN:
        return
    if not bot.user or bot.user.id != BOT_USER_ID:
        return

    content = build_page_content(bot)
    payload = {
        "page_content": {"en": content},
    }
    headers = {
        "Authorization": f"Bearer {TOPGG_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        async with session.patch(
            f"{_TOPGG_API}/projects/@me",
            json=payload,
            headers=headers,
        ) as resp:
            if resp.status in (200, 204):
                log.info(
                    "[%s]: Top.gg page updated (%d commands, %d guilds)",
                    SYSTEM_EMOJIS.success,
                    len({
                        c.qualified_name for c in bot.walk_commands()
                        if not c.hidden and (c.cog is None or "developer" not in c.cog.__module__)
                    }),
                    len(bot.guilds),
                )
            else:
                log.error("[%s]: Top.gg page update failed %s: %s", SYSTEM_EMOJIS.failed, resp.status, await resp.text())
    except aiohttp.ClientError:
        log.exception("[%s]: Top.gg page request error", SYSTEM_EMOJIS.failed)
