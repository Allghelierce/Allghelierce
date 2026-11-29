#!/usr/bin/env python3
"""Builds dark_mode.svg and light_mode.svg: an ASCII orange next to a neofetch-style card.

Stats come from the public GitHub API. Run: GITHUB_TOKEN=... python3 build.py
"""
import json
import math
import os
import urllib.request
from datetime import date, datetime
from html import escape

USER = "Allghelierce"

# ---------- stats ----------

QUERY = """query($login: String!) { user(login: $login) {
  createdAt
  repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
  contributionsCollection { totalCommitContributions contributionCalendar { totalContributions } }
} }"""


def fetch_stats():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"},
    )
    u = json.load(urllib.request.urlopen(req))["data"]["user"]
    c = u["contributionsCollection"]
    return {
        "created": datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00")).date(),
        "repos": u["repositories"]["totalCount"],
        "contributions": c["contributionCalendar"]["totalContributions"],
        "commits": c["totalCommitContributions"],
    }


def uptime(start, today):
    months = (today.year - start.year) * 12 + today.month - start.month
    if today.day < start.day:
        months -= 1
    anchor_y, anchor_m = start.year + (start.month - 1 + months) // 12, (start.month - 1 + months) % 12 + 1
    days = (today - date(anchor_y, anchor_m, min(start.day, 28))).days
    years, months = divmod(months, 12)
    parts = ([f"{years} yr"] if years else []) + [f"{months} mo", f"{days} d"]
    return ", ".join(parts)


# ---------- ASCII orange ----------

ROWS, COLS = 26, 40
RAMP = " .`':;!|jk%M@"  # sparse -> dense


def noise(r, c):
    h = (r * 73856093) ^ (c * 19349663)
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return (h / 0xFFFFFFFF) - 0.5


def orange_art():
    """Each cell is (char, kind, light) where kind is body|leaf|stem and light is 0..1.

    Works in "char-width units": x = column, y = row * ASPECT, so circles come out round.
    """
    ASPECT = 2.2  # a character cell is about 2.2x taller than wide
    ox, oy, R = 20.0, 24.6 * ASPECT - 17.5, 17.5  # orange centre and radius
    L = (-0.5, -0.62, 0.6)
    ln = math.sqrt(sum(v * v for v in L))
    L = tuple(v / ln for v in L)
    # leaf: a pointed blade from the stem top, tilted up and to the right
    sx, sy = ox + 0.5, oy - R - 1.6 * ASPECT  # stem top
    ang = math.radians(-24)
    la, lb = 9.0, 4.0  # half length, half width (char units)
    lcx, lcy = sx + (la - 2.2) * math.cos(ang), sy + (la - 2.2) * math.sin(ang)

    def sample(x, y):
        dx, dy = (x - ox) / R, (y - oy) / R
        d2 = dx * dx + dy * dy
        if d2 <= 1.0:
            z = math.sqrt(1 - d2)
            lam = max(0.0, dx * L[0] + dy * L[1] + z * L[2])
            return "body", 0.3 + 0.64 * lam + lam ** 22 * 0.3
        u = (x - lcx) * math.cos(ang) + (y - lcy) * math.sin(ang)
        v = -(x - lcx) * math.sin(ang) + (y - lcy) * math.cos(ang)
        if abs(u) <= la:
            half = lb * (1 - (u / la) ** 2)
            if abs(v) <= half:
                return "leaf", 0.5 + 0.45 * (1 - abs(v) / max(half, 1e-6)) * (0.6 + 0.4 * (v < 0))
        if abs(x - sx) < 0.6 and sy <= y <= oy - R + 0.8:
            return "stem", 0.5
        return None, 0.0

    grid = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            hits = {}
            for fx in (0.25, 0.75):
                for fy in (0.25, 0.75):
                    kind, light = sample(c + fx, (r + fy) * ASPECT)
                    if kind:
                        hits.setdefault(kind, []).append(light)
            if not hits:
                row.append((" ", None, 0.0))
                continue
            kind = max(hits, key=lambda k: (len(hits[k]), k == "stem"))
            cover = len(hits[kind]) / 4
            if cover < 0.5 and kind != "stem":
                row.append((" ", None, 0.0))
                continue
            light = sum(hits[kind]) / len(hits[kind])
            if kind == "body":
                light = min(1.0, max(0.05, light + noise(r, c) * 0.1))
            if cover < 1:
                light *= 0.75
            row.append(("|" if kind == "stem" else None, kind, light))
        grid.append(row)
    return grid


# ---------- card text ----------

W = 58  # info column width in characters


def kv(key, value, width=W):
    dots = width - len(key) - len(value) - 5
    return [(". ", "dim"), (key, "key"), (": ", "dim"), ("." * max(1, dots) + " ", "dim"), (value, "val")]


def kv2(k1, v1, k2, v2):
    left = kv(k1, v1, 27)
    right = kv(k2, v2, W - 28)[1:]
    return left + [(" | ", "dim")] + right


def section(title):
    return [(f"- {title} ", "text"), ("─" * (W - len(title) - 3), "dim")]


def blank():
    return [(".", "dim")]


def card(stats, today):
    return [
        [("cesar@villegas ", "text"), ("─" * (W - 15), "dim")],
        kv("OS", "macOS"),
        kv("Host", "UC San Diego"),
        kv("Kernel", "Data Science"),
        kv("Location", "San Diego, CA"),
        kv("Shell", "zsh"),
        blank(),
        kv("Languages.Programming", "TypeScript, Python, JavaScript"),
        kv("Languages.Stack", "Next.js, React, Supabase, Docker"),
        blank(),
        section("Projects"),
        kv("Pulp", "gamified notes with an AI tutor"),
        kv("Bioscope", "1st place, DataHacks 2026"),
        kv("Skein", "self-healing drone mesh"),
        kv("Rotorscope", "drone firmware scanner"),
        kv("Penumbra", "rocket-design learning tool"),
        kv("Agent Courtroom", "AI agents put on trial"),
        kv("Nialink", "Discord semantic search bot"),
        blank(),
        section("Contact"),
        kv("Website", "cesarvillegas.me"),
        kv("GitHub", USER),
        blank(),
        section("GitHub Stats"),
        kv2("Repos", str(stats["repos"]), "Contributions.Year", f"{stats['contributions']:,}"),
        kv2("Commits", f"{stats['commits']:,}", "Uptime", uptime(stats["created"], today)),
    ]


# ---------- SVG ----------

THEMES = {
    "dark": {
        "bg": "#161b22", "text": "#c9d1d9", "key": "#ffa657", "val": "#a5d6ff", "dim": "#616e7f",
        "body": ("#9a3412", "#c2410c", "#ea580c", "#f97316", "#fb923c", "#fdba74"),
        "leaf": ("#166534", "#15803d", "#22c55e", "#4ade80"), "stem": "#a16207",
    },
    "light": {
        "bg": "#f6f8fa", "text": "#24292f", "key": "#953800", "val": "#0a3069", "dim": "#8c959f",
        "body": ("#7c2d12", "#9a3412", "#c2410c", "#ea580c", "#f97316", "#fb923c"),
        "leaf": ("#14532d", "#166534", "#15803d", "#16a34a"), "stem": "#854d0e",
    },
}
FONT, LINE, PAD = 15, 20, 24
ART_W = COLS * 9.1
INFO_X = PAD + ART_W + 16
WIDTH = round(INFO_X + W * 9.1 + PAD)
HEIGHT = PAD * 2 + ROWS * LINE - 4


def art_cell(theme, kind, light):
    """Char and colour for one art cell. Dark: bright = dense. Light (ink on paper): dark = dense."""
    t = THEMES[theme]
    if kind == "stem":
        return "|", t["stem"]
    ink = light if theme == "dark" else 0.2 + 0.8 * (1 - light)
    ch = RAMP[min(len(RAMP) - 1, max(1, round(ink * (len(RAMP) - 1))))]
    shades = t[kind]
    return ch, shades[min(len(shades) - 1, int(light * len(shades)))]


def svg(theme, grid, lines):
    t = THEMES[theme]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" font-family="Consolas, \'SF Mono\', Menlo, Monaco, \'DejaVu Sans Mono\', \'Courier New\', monospace" font-size="{FONT}">',
        "<style>"
        f".text{{fill:{t['text']}}}.key{{fill:{t['key']}}}.val{{fill:{t['val']}}}.dim{{fill:{t['dim']}}}"
        "text{white-space:pre}</style>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="14" fill="{t["bg"]}"/>',
    ]
    for r, row in enumerate(grid):
        y = PAD + LINE * r + FONT - 2
        runs, cur, buf = [], None, ""
        for _, kind, light in row:
            ch, col = art_cell(theme, kind, light) if kind else (" ", None)
            if ch == " ":
                col = cur  # spaces join whatever run they are in
            if col != cur and buf:
                runs.append((cur, buf))
                buf = ""
            cur = col
            buf += ch
        if buf:
            runs.append((cur, buf))
        spans = "".join(
            escape(text) if col is None else f'<tspan fill="{col}">{escape(text)}</tspan>' for col, text in runs
        )
        out.append(f'<text x="{PAD}" y="{y}" xml:space="preserve">{spans}</text>')
    offset = (ROWS - len(lines)) // 2
    for i, parts in enumerate(lines):
        y = PAD + LINE * (i + offset) + FONT - 2
        spans = "".join(f'<tspan class="{cls}">{escape(text)}</tspan>' for text, cls in parts)
        out.append(f'<text x="{INFO_X:.0f}" y="{y}" xml:space="preserve">{spans}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    stats = fetch_stats()
    today = date.today()
    grid = orange_art()
    lines = card(stats, today)
    here = os.path.dirname(os.path.abspath(__file__))
    for theme in THEMES:
        with open(os.path.join(here, f"{theme}_mode.svg"), "w") as f:
            f.write(svg(theme, grid, lines))
    print(stats, uptime(stats["created"], today))


if __name__ == "__main__":
    main()
