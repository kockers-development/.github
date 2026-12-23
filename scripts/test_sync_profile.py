import re
import xml.etree.ElementTree as ET

from sync_profile import PROJECTS, describe, release_line, render_block, render_files, text_width, wrap


def test_wrap() -> None:
    lines = wrap("Очень длинное описание нового проекта без короткого текста " * 4, 13.5, "Regular", 234, 2)
    assert len(lines) == 2 and lines[-1].endswith("…")
    lines += wrap("https://github.com/kockers-development/some-very-long-repository-name", 13.5, "Regular", 234, 2)
    assert lines[-1].endswith("…")
    assert all(text_width(line, 13.5, "Regular") <= 234 for line in lines)
    assert wrap("🚀 Быстрый ⭐️ запуск", 13.5, "Regular", 234, 2) == ["Быстрый запуск"]


def test_release_line() -> None:
    day = "2025-09-30T10:00:00Z"
    tags = {"v1.2.0": "1.2.0", "V0.1.1": "0.1.1", "version-1": "version-1"}
    for tag, shown in tags.items():
        assert release_line({"tag_name": tag, "published_at": day}).startswith(f"{shown} · 30 сентября")
    line = release_line({"tag_name": "@kockers/monorepo@10.12.133-beta.1", "published_at": day})
    assert line.endswith("… · 30 сентября 2025") and text_width(line, 13, "Bold") <= 180


def test_profile() -> None:
    release = {"tag_name": "v1.2.0", "published_at": "2025-10-15T10:00:00Z"}
    projects = [describe({"name": slug}, release) for slug, *_ in PROJECTS]
    projects.append(describe({"name": "new_UI-tool", "description": 'Проект <с> "кавычками" & знаком'}, None, 0, b"not a logo"))
    assert projects[0]["release"] == "1.2.0 · 15 октября 2025"
    assert projects[-1]["name"] == "New UI Tool" and projects[-1]["release"] == ""

    files = render_files(projects, {"someone": b"\x89PNG"})
    for content in files.values():
        ET.fromstring(content)

    block = render_block(projects)
    for path in re.findall(r"assets/([^\"]+\.svg)", block):
        assert path in files
    assert not re.search(r"<a [^>]*>\s|\s</a>", block), "a space inside a link is underlined on GitHub"
    ET.fromstring(f"<div>{block}</div>")


if __name__ == "__main__":
    test_wrap()
    test_release_line()
    test_profile()
    print("TEST_OK")
