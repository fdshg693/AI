from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis import targets  # noqa: E402
from analysis.findings import CollectorResult, Finding, load_results  # noqa: E402


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_classify_splits_languages_and_excludes() -> None:
    paths = [
        "tools/a/main.py",
        "site/app/src/page.astro",
        "site/app/src/x.ts",
        "README.md",
        "agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/claude/h.py",
        ".claude/workflows/audit.js",
        "plans/foo/rough/try.py",
        "tools/plans/foo/rough/deep/try.py",
        "templates/core/plans/foo/rough/kept.py",
        "templates/starter/kv/tools/vault/schema.py",
        "templates/core/kv/references/tools/vault/schema.py",
        "tools/a/main.py",  # duplicates are collapsed
    ]
    python, ts, excluded = targets.classify(paths)
    assert python == [
        "templates/core/kv/references/tools/vault/schema.py",
        "templates/core/plans/foo/rough/kept.py",
        "tools/a/main.py",
    ]
    assert ts == ["site/app/src/page.astro", "site/app/src/x.ts"]
    assert excluded == 5


def test_classify_drops_missing_files_without_counting() -> None:
    python, ts, excluded = targets.classify(
        ["a.py", "gone.py"], exists=lambda path: path != "gone.py"
    )
    assert (python, ts, excluded) == (["a.py"], [], 0)


def test_collect_reads_index_and_reports_unchecked_submodules(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg/tracked.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "pkg/deleted.py").write_text("y = 1\n", encoding="utf-8")
    (tmp_path / "web.mjs").write_text("export {}\n", encoding="utf-8")
    (tmp_path / ".gitmodules").write_text(
        '[submodule "sub"]\n\tpath = sub\n\turl = https://example.invalid/sub.git\n',
        encoding="utf-8",
    )
    git(tmp_path, "add", "-A")
    (tmp_path / "pkg/untracked.py").write_text("z = 1\n", encoding="utf-8")
    (tmp_path / "pkg/deleted.py").unlink()

    result = targets.collect(tmp_path)

    assert result.python == ["pkg/tracked.py"]
    assert result.ts == ["web.mjs"]
    assert result.repos == ["."]
    assert result.skipped_repos == ["sub"]

    written = targets.write_lists(result, tmp_path / "out")
    assert written["python"].read_text(encoding="utf-8") == "pkg/tracked.py\n"
    summary = json.loads(written["summary"].read_text(encoding="utf-8"))
    assert summary["skipped_repos"] == ["sub"]
    assert summary["python"] == 1


def test_collector_result_round_trip(tmp_path: Path) -> None:
    finding = Finding(
        tool="ruff",
        rule="C901",
        path="a.py",
        line=3,
        category="complexity",
        message="m",
        symbol="f",
        value=12.0,
    )
    CollectorResult(name="ruff", findings=[finding], duration_s=0.5).write(tmp_path)
    CollectorResult(name="broken", error="boom").write(tmp_path)

    loaded = {result.name: result for result in load_results(tmp_path)}
    assert loaded["ruff"].findings == [finding]
    assert loaded["broken"].error == "boom"
    assert loaded["broken"].findings == []


def test_unknown_category_is_rejected() -> None:
    try:
        Finding(tool="t", rule="r", path="p", line=None, category="nope", message="")
    except ValueError:
        return
    raise AssertionError("expected ValueError")
