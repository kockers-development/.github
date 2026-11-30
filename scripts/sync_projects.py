from pathlib import Path
import base64
import html
import json
import os
import re
import urllib.error
import urllib.request

ORG = "kockers-development"
MAX_PROJECTS = 6
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PROJECTS_DIR = ASSETS / "projects"
README_PATH = ROOT / "profile" / "README.md"

START_MARKER = "<!-- PROJECTS:START -->"
END_MARKER = "<!-- PROJECTS:END -->"

TYPE_ACCENTS = {
    "plugin": ("#3d8bff", "#0062d6"),
    "hook": ("#5fc98a", "#1e7a45"),
    "cli": ("#ffa24c", "#b1550b"),
    "bot": ("#a97bff", "#6d28d9"),
    "web": ("#38bdf8", "#0284c7"),
    "app": ("#f472b6", "#be185d"),
    "lib": ("#34d399", "#059669"),
    "rules": ("#fbbf24", "#b45309"),
}

ENV_TAGS = (
    "antigravity",
    "claude",
    "ai",
    "github",
    "android",
    "windows",
    "macos",
    "linux",
    "cloudflare",
    "mcp",
)

LANG_COLORS = {
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Python": "#3572a5",
    "Rust": "#dea584",
    "Go": "#00add8",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Shell": "#89e051",
    "C#": "#178600",
    "C++": "#f34b7d",
    "Java": "#b07219",
    "Kotlin": "#a97bff",
    "Swift": "#f05138",
    "Ruby": "#701516",
    "PHP": "#4f5d95",
}

THEMES = {
    "dark": {
        "bg": "#1c1c1f",
        "surface": "#242427",
        "border": "#2e2e33",
        "text": "#ececef",
        "muted": "#a8a8af",
        "accent": "#3d8bff",
        "green": "#5fc98a",
    },
    "light": {
        "bg": "#ffffff",
        "surface": "#ebebee",
        "border": "#dedee2",
        "text": "#17171a",
        "muted": "#56565e",
        "accent": "#0062d6",
        "green": "#1e7a45",
    },
}

ICON_CANDIDATES = (
    ".github/icon.svg",
    ".github/logo.svg",
    "assets/logo.svg",
    "assets/icon.svg",
    "logo.svg",
    "icon.svg",
)

FONT_SANS = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"


def github_get_json(url: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{ORG}-profile-sync",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_repos() -> list[dict]:
    url = f"https://api.github.com/orgs/{ORG}/repos?type=public&sort=pushed&per_page=100"
    repos = github_get_json(url)
    filtered = [
        r
        for r in repos
        if not r.get("private")
        and not r.get("archived")
        and r.get("name") != ".github"
    ]
    filtered.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    return filtered[:MAX_PROJECTS]


def fetch_custom_icon_uri(repo_name: str, branch: str) -> str | None:
    for rel_path in ICON_CANDIDATES:
        url = f"https://raw.githubusercontent.com/{ORG}/{repo_name}/{branch}/{rel_path}"
        req = urllib.request.Request(url, headers={"User-Agent": f"{ORG}-profile-sync"})
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read()
        except (urllib.error.URLError, TimeoutError):
            continue
        text = raw.decode("utf-8", errors="ignore")
        if "<svg" in text and "<script" not in text.lower():
            encoded = base64.b64encode(raw).decode("ascii")
            return f"data:image/svg+xml;base64,{encoded}"
    return None


def make_monogram(name: str) -> str:
    parts = [p for p in re.split(r"[-_.\s]+", name) if p]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    clean = re.sub(r"[^A-Za-z0-9]", "", name)
    return (clean[:2] or "KD").upper()


def select_tags(topics: list[str], limit: int = 4) -> list[str]:
    clean = [t.strip().lower() for t in (topics or []) if t and t.strip()]
    type_hits = [t for t in clean if t in TYPE_ACCENTS]
    env_hits = [t for t in clean if t in ENV_TAGS and t not in type_hits]
    rest = [t for t in clean if t not in type_hits and t not in env_hits]
    return (type_hits + env_hits + rest)[:limit]


def wrap_text(text: str, max_chars: int = 50, max_lines: int = 2) -> list[str]:
    words = (text or "Описание пока не добавлено").split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars:
            current = candidate
            continue
        if current:
            lines.append(current)
            current = word
        else:
            lines.append(word[: max_chars - 1] + "…")
            current = ""
        if len(lines) == max_lines:
            break
    if len(lines) < max_lines and current:
        lines.append(current)
    if len(lines) == max_lines:
        joined = " ".join(lines)
        full = " ".join(words)
        if len(joined) < len(full):
            last = lines[-1]
            if len(last) >= max_chars:
                last = last[: max_chars - 1]
            lines[-1] = last.rstrip(" .,;:-") + "…"
    return lines[:max_lines]


def render_card_svg(repo: dict, theme_name: str, icon_uri: str | None, wide: bool = False) -> str:
    c = THEMES[theme_name]
    width = 860 if wide else 422
    height = 172
    name = repo["name"]
    desc = repo.get("description") or "Проект организации Kockers Development"
    lang = repo.get("language") or "Repository"
    lang_color = LANG_COLORS.get(lang, c["accent"])
    stars = int(repo.get("stargazers_count") or 0)
    tags = select_tags(repo.get("topics") or [], limit=6 if wide else 4)
    lines = wrap_text(desc, max_chars=104 if wide else 50, max_lines=2)

    max_name_len = 40 if wide else 20
    safe_name = html.escape(name if len(name) <= max_name_len else name[: max_name_len - 1] + "…")
    safe_lang = html.escape(lang)
    monogram = html.escape(make_monogram(name))
    clip_id = f"icon-{re.sub(r'[^a-zA-Z0-9_-]', '-', name)}-{'w-' if wide else ''}{theme_name}"

    if icon_uri:
        defs_svg = f'<defs><clipPath id="{clip_id}"><rect x="20" y="20" width="38" height="38" rx="10"/></clipPath></defs>\n'
        badge = (
            f'<rect x="20" y="20" width="38" height="38" rx="10" fill="{c["surface"]}" stroke="{c["border"]}" stroke-width="1"/>'
            f'<image href="{icon_uri}" x="24" y="24" width="30" height="30" clip-path="url(#{clip_id})" preserveAspectRatio="xMidYMid meet"/>'
        )
    else:
        defs_svg = ""
        badge = (
            f'<rect x="20" y="20" width="38" height="38" rx="10" fill="{c["surface"]}" stroke="{c["border"]}" stroke-width="1"/>'
            f'<text x="39" y="44" text-anchor="middle" font-family="{FONT_MONO}" font-size="14" font-weight="700" fill="{lang_color}">{monogram}</text>'
        )

    desc_svg = ""
    for idx, line in enumerate(lines):
        y = 84 + idx * 20
        desc_svg += f'<text x="20" y="{y}" font-family="{FONT_SANS}" font-size="13.5" fill="{c["muted"]}">{html.escape(line)}</text>'

    star_text = f"★ {stars}"
    star_w = max(46, len(star_text) * 8 + 16)
    star_x = width - 20 - star_w

    head_tag_svg = ""
    if tags:
        t0 = tags[0]
        label0 = t0 if len(t0) <= 14 else t0[:13] + "…"
        p0_w = max(44, len(label0) * 7 + 16)
        p0_x = star_x - 6 - p0_w
        pair = TYPE_ACCENTS.get(t0)
        accent = (pair[0] if theme_name == "dark" else pair[1]) if pair else c["accent"]
        fill0 = f"{accent}22" if theme_name == "dark" else f"{accent}18"
        head_tag_svg = (
            f'<rect x="{p0_x}" y="22" width="{p0_w}" height="24" rx="12" fill="{fill0}" stroke="{accent}66" stroke-width="1"/>'
            f'<text x="{p0_x + p0_w / 2:.1f}" y="38" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" fill="{accent}">{html.escape(label0)}</text>'
        )

    footer_tags_svg = ""
    cursor_x = width - 20
    for tag in reversed(tags[1:]):
        label = tag if len(tag) <= 14 else tag[:13] + "…"
        pill_w = max(44, len(label) * 7 + 16)
        if cursor_x - pill_w < 135:
            break
        cursor_x -= pill_w
        footer_tags_svg += (
            f'<rect x="{cursor_x}" y="132" width="{pill_w}" height="22" rx="11" fill="{c["surface"]}" stroke="{c["border"]}" stroke-width="1"/>'
            f'<text x="{cursor_x + pill_w / 2:.1f}" y="147" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" fill="{c["muted"]}">{html.escape(label)}</text>'
        )
        cursor_x -= 6

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">\n'
        f'  {defs_svg}'
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="22" fill="{c["bg"]}" stroke="{c["border"]}" stroke-width="1"/>\n'
        f'  {badge}\n'
        f'  <text x="70" y="37" font-family="{FONT_MONO}" font-size="15.5" font-weight="700" fill="{c["text"]}">{safe_name}</text>\n'
        f'  <circle cx="74" cy="51" r="3.5" fill="{c["green"]}"/>\n'
        f'  <text x="83" y="55" font-family="{FONT_SANS}" font-size="11.5" fill="{c["muted"]}">public</text>\n'
        f'  {head_tag_svg}\n'
        f'  <rect x="{star_x}" y="22" width="{star_w}" height="24" rx="12" fill="{c["surface"]}" stroke="{c["border"]}" stroke-width="1"/>\n'
        f'  <text x="{star_x + star_w / 2:.1f}" y="38" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" fill="{c["text"]}">{star_text}</text>\n'
        f'  {desc_svg}\n'
        f'  <circle cx="25" cy="143" r="4.5" fill="{lang_color}"/>\n'
        f'  <text x="36" y="147" font-family="{FONT_SANS}" font-size="12" font-weight="500" fill="{c["text"]}">{safe_lang}</text>\n'
        f'  {footer_tags_svg}\n'
        f'</svg>\n'
    )


def render_empty_block() -> str:
    return (
        '  <picture>\n'
        f'    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/{ORG}/.github/main/assets/projects-dark.svg" />\n'
        f'    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/{ORG}/.github/main/assets/projects-light.svg" />\n'
        f'    <img width="100%" alt="Пока чисто — как и положено на старте. Первые проекты уже в работе" src="https://raw.githubusercontent.com/{ORG}/.github/main/assets/projects-dark.svg" />\n'
        '  </picture>'
    )


def card_picture_html(repo: dict, wide: bool = False) -> str:
    name = repo["name"]
    suffix = "-wide" if wide else ""
    img_w = "100%" if wide else "49%"
    alt = html.escape(f"{name} — {repo.get('description') or ''}".strip(" —"))
    dark_url = f"https://raw.githubusercontent.com/{ORG}/.github/main/assets/projects/{name}{suffix}-dark.svg"
    light_url = f"https://raw.githubusercontent.com/{ORG}/.github/main/assets/projects/{name}{suffix}-light.svg"
    return (
        f'  <a href="https://github.com/{ORG}/{name}">\n'
        '    <picture>\n'
        f'      <source media="(prefers-color-scheme: dark)" srcset="{dark_url}" />\n'
        f'      <source media="(prefers-color-scheme: light)" srcset="{light_url}" />\n'
        f'      <img width="{img_w}" alt="{alt}" src="{dark_url}" />\n'
        '    </picture>\n'
        '  </a>'
    )


def render_projects_block(repos: list[dict]) -> str:
    if not repos:
        return render_empty_block()

    rows: list[str] = []
    for idx in range(0, len(repos), 2):
        pair = repos[idx : idx + 2]
        if len(pair) == 1:
            rows.append(card_picture_html(pair[0], wide=True))
        else:
            rows.append("\n  &nbsp;\n".join(card_picture_html(r, wide=False) for r in pair))
    return "\n  <br /><br />\n".join(rows)


def update_readme(block: str) -> None:
    content = README_PATH.read_text(encoding="utf-8")
    replacement = f"{START_MARKER}\n{block}\n  {END_MARKER}"
    if START_MARKER in content and END_MARKER in content:
        updated = re.sub(
            rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
            replacement,
            content,
            count=1,
            flags=re.DOTALL,
        )
    else:
        updated = re.sub(
            r'<picture>\s*<source[^>]*projects-dark\.svg.*?</picture>',
            replacement,
            content,
            count=1,
            flags=re.DOTALL,
        )
    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")
        print("Updated profile/README.md")


def main() -> None:
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    repos = fetch_repos()
    expected_files: set[str] = set()

    for idx, repo in enumerate(repos):
        name = repo["name"]
        branch = repo.get("default_branch") or "main"
        icon_uri = fetch_custom_icon_uri(name, branch)
        is_wide = len(repos) % 2 == 1 and idx == len(repos) - 1
        suffix = "-wide" if is_wide else ""
        for theme in ("dark", "light"):
            filename = f"{name}{suffix}-{theme}.svg"
            expected_files.add(filename)
            target = PROJECTS_DIR / filename
            svg = render_card_svg(repo, theme, icon_uri, wide=is_wide)
            if not target.exists() or target.read_text(encoding="utf-8") != svg:
                target.write_text(svg, encoding="utf-8")
                print(f"Updated assets/projects/{filename}")

    for existing in PROJECTS_DIR.glob("*.svg"):
        if existing.name not in expected_files:
            existing.unlink()
            print(f"Removed assets/projects/{existing.name}")

    update_readme(render_projects_block(repos))


if __name__ == "__main__":
    main()
