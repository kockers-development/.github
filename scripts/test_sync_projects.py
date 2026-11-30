import xml.etree.ElementTree as ET
from sync_projects import (
    make_monogram,
    render_card_svg,
    render_projects_block,
    select_tags,
    wrap_text,
)


def test_helpers() -> None:
    assert make_monogram("context-guard") == "CG"
    assert make_monogram("app") == "AP"
    assert select_tags(["compact", "antigravity", "plugin", "hook"]) == ["plugin", "hook", "antigravity", "compact"]

    wrapped = wrap_text("One two three four five six seven eight nine ten", max_chars=15, max_lines=2)
    assert len(wrapped) == 2
    assert wrapped[-1].endswith("…")

    repo = {
        "name": "demo-tool",
        "description": "Short <desc> & test",
        "language": "Python",
        "stargazers_count": 3,
        "topics": ["cli", "automation"],
    }
    svg_compact = render_card_svg(repo, "dark", None, wide=False)
    svg_wide = render_card_svg(repo, "light", None, wide=True)
    ET.fromstring(svg_compact)
    ET.fromstring(svg_wide)
    assert 'viewBox="0 0 422 172"' in svg_compact
    assert 'viewBox="0 0 860 172"' in svg_wide
    assert "&lt;desc&gt; &amp; test" in svg_compact

    empty_block = render_projects_block([])
    assert "projects-dark.svg" in empty_block

    single_block = render_projects_block([repo])
    assert "demo-tool-wide-dark.svg" in single_block

    grid_block = render_projects_block([repo, {**repo, "name": "second-tool"}])
    assert "demo-tool-dark.svg" in grid_block
    assert "second-tool-dark.svg" in grid_block


if __name__ == "__main__":
    test_helpers()
    print("TEST_OK")
