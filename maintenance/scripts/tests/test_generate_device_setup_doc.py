from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from plugin_meta.generate import generate_device_setup_doc as gen  # noqa: E402
from plugin_meta.util.device_setup_config import DeviceSetupError, Item  # noqa: E402


def item(**changes: object) -> Item:
    base = {
        "id": "a-key",
        "title": "t",
        "why": "w",
        "level": "required",
        "scope": "device",
        "checks": [{"env": "A"}],
        "fix": "f",
        "doc": "tools/a/README.md#x",
    }
    return Item(**{**base, **changes})


def test_row_links_from_the_doc_folder_and_escapes_pipes() -> None:
    assert gen.row(item(fix="a | b", by_user=True)) == (
        "| `a-key`<br>t | すべて | w | a \\| b（**本人が行う**） "
        "| [手順](../../tools/a/README.md#x) |"
    )


@pytest.mark.parametrize(
    ("when", "text"),
    [
        (
            {"any": [{"command": "x"}, {"hook": "h"}]},
            "`x` を入れた、または フック `h` を入れた",
        ),
        (
            {"any": [{"hook": "*", "agent": "codex"}]},
            "Codex にフックを 1 つでも入れた",
        ),
        (
            {"os": ["macos"], "any": [{"hook": "notify"}]},
            "macOS で、フック `notify` を入れた",
        ),
        ({"any": [{"skill": "s"}]}, "スキル `s` を入れた"),
        ({"note": "n を使う"}, "n を使う"),
    ],
)
def test_when_text(when: dict, text: str) -> None:
    assert gen.when_text(item(when=when)) == text


def test_sections_keep_order_and_drop_empty_ones() -> None:
    section = gen.build_section(
        [item(id="b", level="optional", scope="checkout"), item(), item(id="o", profile="owner")]
    )
    headings = [line for line in section.splitlines() if line.startswith("### ")]
    assert headings == [
        "### 必須（作者の端末だけ）",
        "### 必須",
        "### 任意（このリポジトリの clone ごと）",
    ]


def test_item_without_a_section_is_an_error() -> None:
    with pytest.raises(DeviceSetupError, match="a-key"):
        gen.build_section([item(scope="checkout")])


def test_replace_section_keeps_the_rest_and_is_stable() -> None:
    section = gen.build_section([item()])
    once = gen.replace_section(f"top\n{gen.BEGIN_MARKER}\nold\n{gen.END_MARKER}\nend\n", section)
    assert once.startswith("top\n") and once.endswith("\nend\n") and "old" not in once
    assert gen.replace_section(once, section) == once
