from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.collectors import knip  # noqa: E402


def issue(file: str, **kinds) -> dict:
    return {"file": file, "exports": [], "files": [], "dependencies": [], **kinds}


def test_parse_maps_issue_types() -> None:
    report = {
        "issues": [
            issue("tools/a/src/x.ts", exports=[{"name": "FOO", "line": 3, "col": 1}]),
            issue("tools/a/src/dead.ts", files=[{"name": "tools/a/src/dead.ts"}]),
            issue("tools/a/package.json", devDependencies=[{"name": "tsx", "line": 9}]),
            issue("tools/a/src/y.ts", unresolved=[{"name": "./gone", "line": 1}]),
            issue("tools/a/src/z.ts", somethingNew=[{"name": "q", "line": 2}]),
        ]
    }
    found = {(f.path, f.rule, f.category, f.symbol, f.line) for f in knip.parse(report)}
    assert found == {
        ("tools/a/src/x.ts", "unused-export", "unused", "FOO", 3),
        ("tools/a/src/dead.ts", "unused-file", "unused", None, None),
        ("tools/a/package.json", "unused-dependency", "unused", "tsx", 9),
        ("tools/a/src/y.ts", "unresolved-import", "dependency", "./gone", 1),
        ("tools/a/src/z.ts", "somethingNew", "lint", "q", 2),
    }


def test_parse_prefixes_standalone_paths_and_drops_install_issues() -> None:
    report = {
        "issues": [
            issue("package.json", binaries=[{"name": "next"}]),
            issue("src/lib/a.ts", exports=[{"name": "x", "line": 5}]),
        ]
    }
    findings = knip.parse(report, "mcps/app", installed=False)
    assert [(f.path, f.symbol) for f in findings] == [("mcps/app/src/lib/a.ts", "x")]
    assert len(knip.parse(report, "mcps/app", installed=True)) == 2


def test_dynamic_exports_are_marked() -> None:
    report = {
        "issues": [issue("tools/llm/aim2/src/providers/openai.ts", exports=[{"name": "default"}])]
    }
    (finding,) = knip.parse(report)
    assert "check before removing" in finding.message


def test_workspace_packages(tmp_path: Path) -> None:
    (tmp_path / "pnpm-workspace.yaml").write_text(
        'packages:\n  - "site/a"\n  - tools/b  # comment\nallowBuilds:\n  esbuild: true\n',
        encoding="utf-8",
    )
    assert knip.workspace_packages(tmp_path) == ["site/a", "tools/b"]


def test_standalone_packages() -> None:
    tracked = [
        "package.json",
        "site/a/package.json",
        "mcps/app/package.json",
        "mcps/app/src/x.ts",
        "agent-compat/formats/cline/sample/package.json",
        "templates/starter/x/package.json",
    ]
    assert knip.standalone_packages(tracked, ["site/a"]) == ["mcps/app"]
