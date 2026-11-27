from pathlib import Path
import base64
import re
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
USERS = ["stillmvd", "nestjest"]


def detect_mime(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/png"


def main():
    for login in USERS:
        url = f"https://github.com/{login}.png?size=240"
        data = urllib.request.urlopen(url, timeout=20).read()
        mime = detect_mime(data)
        uri = f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
        for theme in ("dark", "light"):
            svg_path = ASSETS / f"founder-{login}-{theme}.svg"
            if not svg_path.exists():
                continue
            text = svg_path.read_text(encoding="utf-8")
            updated = re.sub(r'href="data:image/[^"]*"', f'href="{uri}"', text, count=1)
            if updated != text:
                svg_path.write_text(updated, encoding="utf-8")
                print(f"Updated {svg_path.name}")


if __name__ == "__main__":
    main()
