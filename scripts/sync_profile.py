from datetime import datetime, timezone
from functools import cache
from html import escape
from math import cos, hypot, pi, sin
from pathlib import Path
import base64
import json
import os
import re
import urllib.error
import urllib.request

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ORG = "kockers-development"
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README_PATH = ROOT / "profile" / "README.md"
RAW = f"https://raw.githubusercontent.com/{ORG}"
START_MARKER = "<!-- PROJECTS:START -->"
END_MARKER = "<!-- PROJECTS:END -->"

PROJECTS = [
    ("kockers-ratings", "Kockers Ratings", "#ff4d8d", "Сайт, где оценивают что угодно: семь критериев и шесть рангов, от dirt до diamond"),
    ("echo-memory", "Echo Memory", "#c4a1ff", "Общая память проектов для Claude Code, Antigravity, OpenCode и Codex"),
    ("kockers-craft", "Kockers Craft", "#ff5e6c", "Справочник приёмов и стилей для агентов и людей"),
    ("kockers-updater", "Kockers Updater", "#5fc98a", "Обновляет плагины и хуки Kockers по релизам GitHub"),
    ("codebase-memory-guard", "Codebase Memory Guard", "#a5a0ff", "Просит проиндексировать крупный проект, прежде чем читать код"),
    ("material-guard", "Material Guard", "#4f94ff", "Сверяет отступы, скругления и зоны нажатия с Material Design 3"),
    ("ru-text-guard", "Ru Text Guard", "#6fd3e8", "Проверяет русские тексты интерфейса, README и коммитов"),
    ("context-guard", "Context Guard", "#ffb13d", "Следит, сколько контекста занято, и вовремя просит сжать"),
]
SPARE_COLORS = ("#b5e06a", "#f3a5e8", "#ffd95a", "#ff9a5c")
FOUNDERS = ("stillmvd", "nestjest")
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()

INK = "#17171a"
DIM = "#2f2430"
LINE = "rgba(23,23,26,.3)"
SHADE = "rgba(23,23,26,.13)"
GAP = 6
MARK = "M35.1 7.1C33.2 7.5 30.9 9.3 29.9 11.1C28.8 12.9 28.8 15.6 28.8 17.8C28.7 20 29.3 22.3 29.7 24.6C30 26.8 30.6 29 31 31.3C31.5 33.5 31.9 35.7 32.4 38C32.8 40.2 33.3 42.4 33.7 44.7C34.1 46.9 34.8 49.3 34.8 51.4C34.8 53.6 34.9 56.1 33.6 57.5C32.3 59 29.3 59.1 27.2 60C25.1 61 23 61.8 21.1 63C19.1 64.1 17.1 65.3 15.4 66.8C13.8 68.4 12.1 70.1 11 72.1C9.9 74 9.1 76.3 8.9 78.5C8.8 80.7 9.1 83.2 10 85.2C10.9 87.1 12.6 89.1 14.3 90.3C16.1 91.6 18.6 92.2 20.8 92.4C23 92.7 25.4 92.4 27.6 91.8C29.7 91.1 31.8 89.9 33.5 88.5C35.3 87.1 36.8 85.3 38 83.4C39.3 81.5 40.2 79.4 40.9 77.2C41.6 75.1 42 72.8 42.4 70.5C42.8 68.3 42.5 65.2 43.2 63.7C43.9 62.3 45.3 61.2 46.4 61.9C47.6 62.5 48.9 65.7 50 67.7C51.1 69.7 52 71.8 53 73.8C54.1 75.9 55.1 77.9 56.3 79.8C57.5 81.8 58.8 83.7 60.3 85.4C61.8 87.1 63.4 88.8 65.3 90.1C67.1 91.3 69.3 92.5 71.5 92.8C73.6 93 76.5 92.7 78 91.5C79.5 90.2 80.6 87.4 80.5 85.4C80.5 83.4 79.1 80.9 77.6 79.5C76.1 78 73.5 77.6 71.4 76.8C69.3 75.9 67 75.3 65.1 74.2C63.2 73 61.5 71.4 59.9 69.8C58.3 68.2 57.2 66.1 55.8 64.3C54.4 62.5 53.2 60.5 51.6 59C50 57.4 46.2 56.5 46.1 55.1C46 53.7 49.4 52 51.1 50.7C52.9 49.3 55 48.2 56.9 47C58.9 45.8 60.8 44.7 62.8 43.6C64.8 42.5 66.8 41.4 68.8 40.3C70.8 39.2 72.8 38.1 74.8 37C76.8 35.8 78.7 34.6 80.6 33.3C82.4 31.9 84.3 30.5 85.8 28.9C87.3 27.2 89 25.4 89.9 23.4C90.7 21.4 91.4 18.7 90.8 16.8C90.3 14.8 88.3 12.6 86.5 11.8C84.7 11 81.9 11.3 79.9 12C77.8 12.6 75.8 14.1 74.1 15.5C72.3 16.9 70.9 18.8 69.4 20.5C67.9 22.2 66.5 24.1 65.2 25.9C63.8 27.7 62.5 29.6 61.1 31.4C59.8 33.2 58.4 35.1 57 36.9C55.6 38.7 54.2 40.5 52.7 42.2C51.2 43.9 49.7 46.1 48.1 47.3C46.5 48.4 44.1 50 43.3 49.1C42.4 48.3 43 44.6 43 42.3C42.9 40 42.9 37.7 42.9 35.5C43 33.2 43.2 30.9 43.4 28.6C43.6 26.4 43.9 24.1 44 21.8C44.2 19.5 44.6 17.1 44.2 15C43.8 12.8 43 10.2 41.5 8.9C39.9 7.6 37 6.8 35.1 7.1Z"
MARK_HOLE = "M33.8 62.7C34.4 62.6 35.3 63.1 35.6 63.6C35.9 64.2 35.5 65.3 35.5 66.2C35.4 67 35.3 67.8 35.2 68.7C35.1 69.5 35 70.3 34.9 71.2C34.8 72 34.6 72.8 34.4 73.6C34.2 74.4 33.9 75.2 33.6 76C33.3 76.8 32.9 77.6 32.5 78.3C32.1 79 31.6 79.7 31.1 80.4C30.5 81 29.9 81.6 29.2 82C28.5 82.5 27.8 83 27 83.3C26.3 83.6 25.4 83.8 24.6 83.9C23.8 84 22.9 83.9 22.1 83.7C21.3 83.5 20.4 83.1 19.8 82.6C19.2 82.1 18.8 81.3 18.5 80.5C18.2 79.7 18 78.8 18.1 78C18.1 77.2 18.4 76.4 18.7 75.6C19 74.8 19.4 74.1 19.9 73.4C20.3 72.7 20.9 72 21.4 71.4C22 70.8 22.7 70.3 23.3 69.7C23.9 69.2 24.6 68.7 25.3 68.2C25.9 67.6 26.6 67.2 27.3 66.7C28 66.2 28.7 65.8 29.4 65.3C30.1 64.8 30.9 64.4 31.6 64C32.3 63.6 33.1 62.8 33.8 62.7Z"

CSS = {
    "beat": "@keyframes beat{0%,70%,to{transform:none}78%{transform:rotate(-7deg) scale(1.06)}88%{transform:rotate(4deg)}}.beat{transform-box:fill-box;transform-origin:center;animation:beat 5s ease-in-out infinite}",
    "wave": "@keyframes wave{0%,to{opacity:1}45%{opacity:.2}}.wave{animation:wave 2.4s ease-in-out infinite}",
    "twinkle": "@keyframes twinkle{0%,60%,to{transform:none}75%{transform:scale(.62) rotate(45deg)}}.twinkle{transform-box:fill-box;transform-origin:center;animation:twinkle 4.5s ease-in-out infinite}",
    "turn": "@keyframes turn{0%,35%{transform:none}65%,to{transform:rotate(180deg)}}.turn{transform-origin:64px 64px;animation:turn 4s cubic-bezier(.3,0,.1,1) infinite}",
    "node": "@keyframes node{0%,60%,to{transform:none}25%{transform:scale(1.45)}}.node{transform-box:fill-box;transform-origin:center;animation:node 2.4s ease-in-out infinite}",
    "hop": "@keyframes hop{0%,55%,to{transform:none}75%{transform:translateY(-9px)}}.hop{animation:hop 3.2s cubic-bezier(.3,0,.2,1) infinite}",
    "tick": "@keyframes tick{0%,12%,to{stroke-dashoffset:26}35%,92%{stroke-dashoffset:0}}.tick{stroke-dasharray:26;animation:tick 5s ease-out infinite}",
    "fill": "@keyframes fill{0%,8%,to{stroke-dashoffset:78}70%,88%{stroke-dashoffset:18}}.fill{stroke-dasharray:100;stroke-dashoffset:40;animation:fill 6s cubic-bezier(.3,0,.2,1) infinite}",
    "needle": "@keyframes needle{0%,8%,to{transform:rotate(-68deg)}70%,88%{transform:rotate(74deg)}}.needle{transform-origin:64px 70px;transform:rotate(25deg);animation:needle 6s cubic-bezier(.3,0,.2,1) infinite}",
    "rank": "@keyframes rank{0%,16%,to{transform:scale(1.28);opacity:1}20%,97%{transform:none;opacity:.4}}.rank{transform-box:fill-box;transform-origin:center;opacity:.4;animation:rank 15s ease-in-out infinite}",
    "ring": "@keyframes ring{0%{transform:scale(.06);opacity:.95}85%{opacity:.25}to{transform:none;opacity:0}}.ring{transform-box:fill-box;transform-origin:center;opacity:0;animation:ring 6s linear infinite}",
    "lamp": "@keyframes lamp{0%{transform:none;opacity:1}20%,to{transform:scale(.3);opacity:0}}.lamp{transform-box:fill-box;transform-origin:center;animation:lamp 1.5s ease-out infinite}",
    "snap": "@keyframes snap{0%,12%,to{transform:var(--off)}30%,86%{transform:none}}.snap{transform-box:fill-box;transform-origin:center;animation:snap 7s cubic-bezier(.2,0,0,1) infinite}",
    "live": ".still{display:none}@media(prefers-reduced-motion:reduce){.live{display:none}.still{display:inline}}",
}
CALM = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"


def fetch(url: str) -> bytes:
    headers = {"User-Agent": f"{ORG}-profile-sync"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as resp:
        return resp.read()


def fetch_or_none(url: str) -> bytes | None:
    try:
        return fetch(url)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


@cache
def font(weight: str) -> TTFont:
    return TTFont(ROOT / "scripts" / "fonts" / f"KockersSans-{weight}.woff2")


@cache
def glyph(weight: str, char: str) -> tuple[str, int]:
    face = font(weight)
    name = face.getBestCmap().get(ord(char), ".notdef")
    pen = SVGPathPen(face.getGlyphSet(), ntos=lambda n: str(round(n)))
    face.getGlyphSet()[name].draw(pen)
    return pen.getCommands(), face["hmtx"][name][0]


def text_width(text: str, size: float, weight: str) -> float:
    return sum(glyph(weight, c)[1] for c in text) * size / font(weight)["head"].unitsPerEm


def wrap(text: str, size: float, weight: str, width: float, max_lines: int) -> list[str]:
    known = font(weight).getBestCmap()
    lines = [""]
    for word in "".join(c for c in text if c.isspace() or ord(c) in known).split():
        candidate = f"{lines[-1]} {word}".strip()
        if lines[-1] and text_width(candidate, size, weight) > width:
            lines.append(word)
        else:
            lines[-1] = candidate
    overflow = len(lines) > max_lines
    lines = lines[:max_lines]
    for i, line in enumerate(lines):
        if text_width(line, size, weight) > width or (overflow and i == max_lines - 1):
            while text_width(line + "…", size, weight) > width:
                line = line[:-1]
            lines[i] = line.rstrip(" .,;:-") + "…"
    return lines


class Canvas:
    def __init__(self) -> None:
        self.glyphs: dict[tuple[str, str], str] = {}

    def text(self, x: float, y: float, text: str, size: float, weight: str, fill: str, end: bool = False) -> str:
        scale = size / font(weight)["head"].unitsPerEm
        if end:
            x -= text_width(text, size, weight)
        uses, at = [], 0
        for char in text:
            path, advance = glyph(weight, char)
            if path:
                key = self.glyphs.setdefault((weight, char), f"g{len(self.glyphs)}")
                uses.append(f'<use href="#{key}" x="{at}"/>')
            at += advance
        return f'<g transform="translate({x:g} {y:g}) scale({scale:.5f} {-scale:.5f})" fill="{fill}">{"".join(uses)}</g>'

    def lines(self, x: float, y: float, lines: list[str], size: float, weight: str, fill: str, step: float) -> str:
        return "".join(self.text(x, y + i * step, line, size, weight, fill) for i, line in enumerate(lines))

    def svg(self, width: float, height: float, body: str, css: str = "", defs: str = "") -> str:
        used = {name for names in re.findall(r'class="([^"]+)"', body) for name in names.split()}
        css += "".join(rule for name, rule in CSS.items() if name in used)
        style = f"<style>{css}{CALM}</style>" if css else ""
        glyphs = "".join(f'<path id="{key}" d="{glyph(*pair)[0]}"/>' for pair, key in self.glyphs.items())
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" viewBox="0 0 {width:g} {height:g}">'
            f"{style}<defs>{defs}{glyphs}</defs>{body}</svg>\n"
        )


def sign_ratings() -> str:
    return f'<path class="beat" d="{MARK}{MARK_HOLE}" fill="{INK}" fill-rule="evenodd"/>'


def sign_echo() -> str:
    return (
        f'<g transform="translate(50 50) scale(.5) translate(-130 -128)" stroke="{INK}" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M52 60H100A14 14 0 0 1 114 74V192L76 164L38 192V74A14 14 0 0 1 52 60Z" fill="{INK}" stroke-width="8"/>'
        '<g fill="none" stroke-width="22"><path class="wave" d="M144 84A56 56 0 0 1 144 172"/>'
        '<path class="wave" style="animation-delay:.35s" d="M180 56A96 96 0 0 1 180 200"/></g></g>'
    )


def sign_craft() -> str:
    return (
        '<g transform="translate(50 50) scale(.5) translate(-134 -124)">'
        '<path d="M64 52V192H204" fill="none" stroke="#fff" stroke-width="34" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path class="twinkle" d="M156 42C164 84 176 96 218 104C176 112 164 124 156 166C148 124 136 112 94 104C136 96 148 84 156 42Z" fill="{INK}"/></g>'
    )


def sign_updater() -> str:
    return (
        f'<g transform="translate(50 50) scale(1.62) translate(-64 -64)"><path class="turn" fill="none" stroke="{INK}" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round" '
        'd="M42 58A24 24 0 0 1 84 48M84 36L86 50L72 49M86 70A24 24 0 0 1 44 80M44 92L42 78L56 79"/></g>'
    )


def sign_graph() -> str:
    nodes = "".join(
        f'<circle class="node" style="animation-delay:{i * 0.4:g}s" cx="{x}" cy="{y}" r="7.5"/>'
        for i, (x, y) in enumerate([(64, 36), (84, 46), (84, 74), (64, 92), (44, 74), (44, 46)])
    )
    return (
        f'<g transform="translate(50 50) scale(1.38) translate(-64 -64)" fill="{INK}">'
        f'<path d="M44 46L64 36L84 46V74L64 92L44 74ZM44 46L84 74M84 46L44 74" fill="none" stroke="{INK}" stroke-opacity=".45" stroke-width="4" stroke-linejoin="round"/>{nodes}</g>'
    )


def sign_material() -> str:
    return (
        '<g transform="translate(50 50) scale(1.6) translate(-64 -62)">'
        f'<path d="M42 84V46L64 68L86 46V84" fill="none" stroke="{INK}" stroke-width="9.5" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle class="hop" cx="64" cy="43" r="6.5" fill="{INK}"/></g>'
    )


def sign_text() -> str:
    return (
        f'<g transform="translate(50 50) scale(1.34) translate(-68 -69)" fill="none" stroke="{INK}" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M36 44H82M36 62H60M36 80H54" stroke-width="7.5"/><circle cx="84" cy="77" r="17" stroke-width="6.5"/>'
        '<path class="tick" d="M76.5 77L82 82.5L92 72" stroke-width="6"/></g>'
    )


def sign_context() -> str:
    arc = f'd="M38 84A30 30 0 1 1 90 84" fill="none" stroke="{INK}" stroke-width="10" stroke-linecap="round"'
    return (
        f'<g transform="translate(50 50) scale(1.42) translate(-64 -66)"><path {arc} stroke-opacity=".28"/><path class="fill" pathLength="100" {arc}/>'
        f'<path class="needle" d="M64 70V49" stroke="{INK}" stroke-width="6" stroke-linecap="round"/><circle cx="64" cy="70" r="7" fill="{INK}"/></g>'
    )


SIGNS = {
    "kockers-ratings": sign_ratings,
    "echo-memory": sign_echo,
    "kockers-craft": sign_craft,
    "kockers-updater": sign_updater,
    "codebase-memory-guard": sign_graph,
    "material-guard": sign_material,
    "ru-text-guard": sign_text,
    "context-guard": sign_context,
}

LEVELS = [
    (0.3, 0.22, 0.34, 0.2, 0.3, 0.26, 0.2),
    (0.45, 0.5, 0.32, 0.46, 0.4, 0.5, 0.36),
    (0.6, 0.48, 0.66, 0.55, 0.5, 0.62, 0.58),
    (0.7, 0.78, 0.6, 0.74, 0.8, 0.62, 0.72),
    (0.86, 0.74, 0.88, 0.8, 0.78, 0.9, 0.82),
    (0.98, 0.94, 0.9, 1, 0.96, 0.92, 0.98),
]


def heptagon(cx: float, cy: float, radii: list[float]) -> str:
    return " ".join(f"{cx + r * sin(i / 7 * 2 * pi):.1f},{cy - r * cos(i / 7 * 2 * pi):.1f}" for i, r in enumerate(radii))


def scene_ratings(w: float, h: float) -> str:
    cx, cy, radius = w * 0.31, h / 2, min(h * 0.41, w * 0.25)
    levels = [heptagon(cx, cy, [radius * v for v in level]) for level in LEVELS]
    steps = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 0]
    outer = heptagon(cx, cy, [radius] * 7)
    grid = "".join(f'<polygon points="{heptagon(cx, cy, [radius * k] * 7)}"/>' for k in (1, 0.66, 0.33))
    spokes = "".join(f"M{cx:.1f} {cy:.1f}L{point}" for point in outer.split())
    shape = f'fill="#fff" fill-opacity=".72" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"'
    morph = (
        '<animate attributeName="points" dur="15s" repeatCount="indefinite" calcMode="spline" '
        f'keySplines="{";".join([".3 0 .1 1"] * 12)}" keyTimes="{";".join(f"{i / 12:.4f}" for i in range(13))}" values="{";".join(levels[i] for i in steps)}"/>'
    )
    size = min(h * 0.2, w * 0.088)
    ranks = ""
    for i in range(6):
        x = w * 0.72 + (1 if i % 2 else -1) * size * 0.72
        y = cy + (1 - i // 2) * size * 1.36
        a, b = size * 0.5, size * 0.29
        ranks += (
            f'<path class="rank" style="animation-delay:{i * 2.5 - 15:g}s" d="M{x:.1f} {y - 2 * b:.1f}l{a:.1f} {b:.1f}v{2 * b:.1f}l{-a:.1f} {b:.1f}l{-a:.1f} {-b:.1f}v{-2 * b:.1f}z" '
            f'fill="{INK}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
        )
    return (
        f'<g fill="none" stroke="{LINE}" stroke-width="1.5">{grid}<path d="{spokes}"/></g>'
        f'<polygon class="still" points="{levels[4]}" {shape}/><polygon class="live" points="{levels[0]}" {shape}>{morph}</polygon>{ranks}'
    )


def scene_echo(w: float, h: float) -> str:
    x, y, reach = w * 0.2, h / 2, w * 0.78
    rings = "".join(
        f'<circle class="ring" style="animation-delay:{i * -1.5:g}s" cx="{x + 12:g}" cy="{y:g}" r="{reach:.1f}" vector-effect="non-scaling-stroke"/>'
        for i in range(4)
    )
    lamps = ""
    for a, b in ((0.56, 0.22), (0.76, 0.4), (0.62, 0.66), (0.86, 0.8)):
        delay = hypot(a * w - x, b * h - y) / reach * 6 - 6
        at = f'cx="{a * w:.1f}" cy="{b * h:.1f}" r="13"'
        lamps += f'<circle class="lamp" style="animation-delay:{delay:.2f}s" {at} fill="{INK}"/><circle {at} fill="none" stroke="{INK}" stroke-width="2.5"/>'
    return (
        f'<g fill="none" stroke="{INK}" stroke-width="2.5">{rings}</g>'
        f'<path d="M{x - 14:g} {y - 34:g}h28a8 8 0 0 1 8 8v64l-22-16l-22 16v-64a8 8 0 0 1 8-8z" fill="{INK}"/>{lamps}'
    )


def scene_craft(w: float, h: float) -> str:
    unit = min(h / 8, w / 14.5)
    left, top = w / 2 - unit * 6.5, h / 2 - unit * 4
    grid = "".join(f"M{left % unit + i * unit:.1f} 0V{h:g}" for i in range(int(w / unit) + 1))
    grid += "".join(f"M0 {top % unit + i * unit:.1f}H{w:g}" for i in range(int(h / unit) + 1))
    blocks = ""
    for i, (x, y, bw, bh, fill, angle, dx, dy) in enumerate(
        [
            (0, 1, 4, 4, INK, -11, -3, 6),
            (5, 1, 8, 1, "#fff", 5, 6, -7),
            (5, 3, 6, 1, "#fff", -6, 18, 5),
            (0, 6, 6, 1, "#fff", 4, -6, 8),
            (8, 5, 5, 2, INK, 9, 5, 9),
        ]
    ):
        blocks += (
            f'<rect class="snap" style="--off:translate({dx}px,{dy}px) rotate({angle}deg);animation-delay:{i * 0.12:g}s" '
            f'x="{left + x * unit:.1f}" y="{top + y * unit:.1f}" width="{bw * unit:.1f}" height="{bh * unit:.1f}" rx="{min(9, bh * unit / 2):.1f}" fill="{fill}"/>'
        )
    return f'<path d="{grid}" stroke="{LINE}" stroke-opacity=".5" fill="none"/>{blocks}'


SCENES = {"kockers-ratings": scene_ratings, "echo-memory": scene_echo, "kockers-craft": scene_craft}


def card(project: dict, width: float, height: float, draw) -> str:
    canvas = Canvas()
    w, h = width - GAP * 2, height - GAP * 2
    clip = f'<clipPath id="c"><rect width="{w:g}" height="{h:g}" rx="24"/></clipPath>'
    body = f'<g transform="translate({GAP} {GAP})" clip-path="url(#c)"><rect width="{w:g}" height="{h:g}" fill="{project["color"]}"/>{draw(canvas, w, h)}</g>'
    return canvas.svg(width, height, body, defs=clip)


def sign(project: dict, x: float, y: float, size: float) -> str:
    return f'<g transform="translate({x:g} {y:g}) scale({size / 100:g})">{project["sign"]}</g>'


def scene(project: dict, x: float, w: float, h: float) -> str:
    return f'<rect x="{x:g}" width="{w:g}" height="{h:g}" fill="{SHADE}"/><svg x="{x:g}" width="{w:g}" height="{h:g}">{SCENES[project["repo"]](w, h)}</svg>'


def card_wide(project: dict) -> str:
    def draw(canvas: Canvas, w: float, h: float) -> str:
        return (
            scene(project, w - 372, 372, h)
            + sign(project, 28, 30, 60)
            + canvas.text(28, 134, project["name"], 34, "Bold", INK)
            + canvas.lines(28, 166, wrap(project["text"], 17, "Regular", 380, 3), 17, "Regular", DIM, 24)
            + canvas.text(w - 392, 62, project["release"], 15, "Bold", INK, end=True)
        )

    return card(project, 828, 250, draw)


def card_half(project: dict) -> str:
    def draw(canvas: Canvas, w: float, h: float) -> str:
        return (
            scene(project, w - 138, 138, h)
            + sign(project, 20, 20, 44)
            + canvas.text(76, 47, project["release"], 13, "Bold", INK)
            + canvas.text(20, 96, project["name"], 22, "Bold", INK)
            + canvas.lines(20, 121, wrap(project["text"], 14, "Regular", 236, 3), 14, "Regular", DIM, 18.5)
        )

    return card(project, 414, 190, draw)


def card_phone(project: dict) -> str:
    def draw(canvas: Canvas, w: float, h: float) -> str:
        return (
            scene(project, 0, w, 124)
            + sign(project, 18, 140, 34)
            + canvas.text(62, 163, project["name"], 19, "Bold", INK)
            + canvas.lines(18, 196, wrap(project["text"], 14, "Regular", w - 34, 3), 14, "Regular", DIM, 19)
            + canvas.text(18, h - 18, project["release"], 13, "Bold", INK)
        )

    return card(project, 276, 302, draw)


def card_tile(project: dict) -> str:
    def draw(canvas: Canvas, w: float, h: float) -> str:
        name = wrap(project["name"], 16.5, "Bold", w - 84, 2)
        return (
            sign(project, 16, 15, 40)
            + canvas.lines(68, 41 if len(name) == 1 else 32, name, 16.5, "Bold", INK, 18)
            + canvas.lines(16, 78, wrap(project["text"], 13.5, "Regular", w - 30, 2), 13.5, "Regular", DIM, 18)
            + canvas.text(16, h - 15, project["release"], 13, "Bold", INK)
        )

    return card(project, 276, 152, draw)


def hero(width: int, height: int, scale: float, layers: int) -> str:
    colors = [color for _, _, color, _ in PROJECTS]
    count, step, tempo = len(colors), 36, 5
    frames = "".join(f"{k * 100 / count:g}%{{stroke:{colors[-k % count]};fill:{colors[-k % count]}}}" for k in range(count))
    css = (
        "@keyframes grow{from{stroke-width:var(--a)}to{stroke-width:var(--b)}}"
        f"@keyframes hue{{{frames}to{{stroke:{colors[0]};fill:{colors[0]}}}}}"
        f".w{{animation:grow {tempo}s linear infinite,hue {tempo * count}s step-end infinite}}"
    )
    waves = "".join(
        f'<use href="#k" class="w" fill="{colors[i % count]}" stroke="{colors[i % count]}" stroke-width="{i * step}" '
        f'style="--a:{i * step}px;--b:{(i + 1) * step}px;animation-delay:0s,{-(-i % count) * tempo}s"/>'
        for i in reversed(range(layers))
    )
    defs = (
        f'<clipPath id="c"><rect x="{GAP}" y="{GAP}" width="{width - GAP * 2}" height="{height - GAP * 2}" rx="28"/></clipPath>'
        f'<path id="k" d="{MARK}" stroke-linejoin="round"/>'
    )
    body = (
        f'<g clip-path="url(#c)"><rect width="{width}" height="{height}" fill="{INK}"/>'
        f'<g transform="translate({width / 2 - 50 * scale:g} {height / 2 - 50 * scale:g}) scale({scale})">{waves}'
        f'<use href="#k" fill="{INK}" stroke="{INK}" stroke-width="5"/><path d="{MARK}{MARK_HOLE}" fill="#fff" fill-rule="evenodd"/></g></g>'
    )
    return Canvas().svg(width, height, body, css=css, defs=defs)


def founder(login: str, avatar: bytes, dark: bool) -> str:
    canvas = Canvas()
    width = round(text_width(login, 17, "Bold")) + 92
    mime = "png" if avatar.startswith(b"\x89PNG") else "jpeg"
    fill, ink = ("#1c1c1f", "#ececef") if dark else ("#f1f1f4", "#17171a")
    body = (
        f'<rect x="7" y="7" width="{width - 18}" height="50" rx="25" fill="{fill}"/>'
        f'<image href="data:image/{mime};base64,{base64.b64encode(avatar).decode()}" x="13" y="13" width="38" height="38" clip-path="url(#c)"/>'
        f"{canvas.text(62, 38, login, 17, 'Bold', ink)}"
    )
    return canvas.svg(width, 68, body, defs='<clipPath id="c"><circle cx="32" cy="32" r="19"/></clipPath>')


def release_line(release: dict | None) -> str:
    if not release:
        return ""
    day = datetime.fromisoformat(release["published_at"])
    year = "" if day.year == datetime.now(timezone.utc).year else f" {day.year}"
    date = f" · {day.day} {MONTHS[day.month - 1]}{year}"
    tag = re.sub(r"^[vV]\.?(?=\d)", "", release["tag_name"])
    return wrap(tag, 13, "Bold", 180 - text_width(date, 13, "Bold"), 1)[0] + date


def describe(repo: dict, release: dict | None, index: int = 0, logo: bytes | None = None) -> dict:
    known = {slug: (name, color, text) for slug, name, color, text in PROJECTS}
    slug = repo["name"]
    name, color, text = known.get(slug) or (
        " ".join(word[:1].upper() + word[1:] for word in re.split(r"[-_]+", slug) if word),
        SPARE_COLORS[index % len(SPARE_COLORS)],
        repo.get("description") or "",
    )
    if slug in SIGNS:
        art = SIGNS[slug]()
    elif logo and b"<svg" in logo:
        art = f'<image href="data:image/svg+xml;base64,{base64.b64encode(logo).decode()}" width="100" height="100"/>'
    else:
        art = sign_ratings()
    return {"repo": slug, "name": name, "color": color, "text": text, "sign": art, "release": release_line(release)}


def load_projects() -> list[dict]:
    api = "https://api.github.com"
    repos = json.loads(fetch(f"{api}/orgs/{ORG}/repos?type=public&sort=created&direction=asc&per_page=100"))
    alive = {r["name"]: r for r in repos if not r["archived"] and r["name"] != ".github"}
    if not alive:
        raise SystemExit("GitHub returned no public repositories")
    order = [slug for slug, *_ in PROJECTS if slug in alive]
    fresh = [slug for slug in alive if slug not in order]
    projects = []
    for slug in order + fresh:
        release = fetch_or_none(f"{api}/repos/{ORG}/{slug}/releases/latest")
        logo = fetch_or_none(f"{RAW}/{slug}/HEAD/assets/logo.svg") if slug in fresh else None
        index = fresh.index(slug) if slug in fresh else 0
        projects.append(describe(alive[slug], json.loads(release) if release else None, index, logo))
    return projects


def picture(project: dict, width: str, phone: bool) -> str:
    base = f"{RAW}/.github/main/assets/projects"
    file = f"{project['repo']}.svg"
    small = f"{base}/phone/{file}" if phone else f"{base}/{file}"
    alt = escape(f"{project['name']}: {project['text']}".rstrip(": "))
    return (
        f'<a href="https://github.com/{ORG}/{project["repo"]}"><picture>'
        f'<source media="(max-width: 1150px)" srcset="{small}" width="276" />'
        f'<img align="top" width="{width}" alt="{alt}" src="{base}/{file}" /></picture></a>'
    )


def render_block(projects: list[dict]) -> str:
    featured = [p for p in projects if p["repo"] in SCENES]
    tiles = [p for p in projects if p["repo"] not in SCENES]
    groups = [
        [picture(p, "50%" if i else "100%", True) for i, p in enumerate(featured)],
        [picture(p, "33.33%", False) for p in tiles],
    ]
    return "\n\n".join('<p align="center"><!--\n  -->' + "<!--\n  -->".join(group) + "<!--\n--></p>" for group in groups if group)


def render_files(projects: list[dict], avatars: dict[str, bytes]) -> dict[str, str]:
    files = {"hero.svg": hero(828, 288, 1.9, 13), "hero-phone.svg": hero(360, 300, 1.75, 8)}
    featured = [p for p in projects if p["repo"] in SCENES]
    for project in projects:
        file = f"{project['repo']}.svg"
        if project in featured:
            files[f"projects/{file}"] = card_half(project) if project is not featured[0] else card_wide(project)
            files[f"projects/phone/{file}"] = card_phone(project)
        else:
            files[f"projects/{file}"] = card_tile(project)
    for login, avatar in avatars.items():
        files[f"founders/{login}-dark.svg"] = founder(login, avatar, True)
        files[f"founders/{login}-light.svg"] = founder(login, avatar, False)
    return files


def main() -> None:
    projects = load_projects()
    avatars = {login: fetch(f"https://github.com/{login}.png?size=80") for login in FOUNDERS}
    files = render_files(projects, avatars)
    for name, content in files.items():
        target = ASSETS / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
    for existing in (ASSETS / "projects").rglob("*.svg"):
        if existing.relative_to(ASSETS).as_posix() not in files:
            existing.unlink()
    readme = README_PATH.read_text(encoding="utf-8")
    head, rest = readme.split(START_MARKER)
    tail = rest.split(END_MARKER)[1]
    README_PATH.write_text(f"{head}{START_MARKER}\n{render_block(projects)}\n{END_MARKER}{tail}", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
