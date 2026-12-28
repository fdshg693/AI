from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from plans import __main__ as plans_list  # noqa: E402
from plans.__main__ import Row  # noqa: E402

LINTER = plans_list.load_linter(plans_list.REPO_ROOT)
LOCKER = plans_list.load_locker(plans_list.REPO_ROOT, LINTER)


def _plan(path: Path, status: str, **steps: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(f"  {name}: {state}\n" for name, state in steps.items())
    text = f"---\ntype: Plan\nstatus: {status}\nsteps: # in order\n{body}---\n\n# x\n"
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "tools/.git").mkdir(parents=True)
    (tmp_path / "skills/.git").mkdir(parents=True)
    (tmp_path / ".gitmodules").write_text(
        '[submodule "tools"]\n\tpath = tools\n[submodule "skills"]\n\tpath = skills\n',
        encoding="utf-8",
    )
    (tmp_path / "plans").mkdir()
    (tmp_path / "skills/plans").symlink_to(tmp_path / "plans", target_is_directory=True)
    return tmp_path


def test_lists_unfinished_plans_of_every_repository(root: Path) -> None:
    _plan(root / "plans/big/00-overview.md", "implementing-in-progress", a="done", b="in-progress")
    _plan(root / "plans/finished.md", "implementing-done", a="done")
    _plan(root / "plans/references/sample.md", "ready", a="todo")
    (root / "plans/AGENTS.md").write_text("# rules\n", encoding="utf-8")
    _plan(root / "tools/plans/small.md", "implementing-started", a="paused", b="todo")
    assert plans_list.collect(root, LINTER) == [
        Row("umbrella", "big", "implementing-in-progress", "b (in-progress)"),
        Row("tools", "small.md", "implementing-started", "a (paused)", "a"),
    ]


def test_unreadable_plans_are_listed(root: Path) -> None:
    (root / "plans/bytes.md").write_bytes(b"---\nstatus: \xff\n---\n")
    (root / "plans/none.md").write_text("# no frontmatter\n", encoding="utf-8")
    (root / "plans/open.md").write_text("---\nstatus: ready\n", encoding="utf-8")
    (root / "plans/steps.md").write_text(
        "---\nstatus: ready\nsteps:\n  - a\n---\n", encoding="utf-8"
    )
    assert plans_list.collect(root, LINTER) == [
        Row("umbrella", "bytes.md", plans_list.UNREADABLE),
        Row("umbrella", "none.md", plans_list.UNREADABLE),
        Row("umbrella", "open.md", plans_list.UNREADABLE),
        Row("umbrella", "steps.md", "ready"),
    ]


def test_a_paused_step_behind_the_current_one_is_shown() -> None:
    steps = {"a": "done", "b": "paused", "c": "in-progress", "d": "todo"}
    assert plans_list.current_step(steps) == "b (paused)"
    assert plans_list.current_step({"a": "done", "b": "todo"}) == "b (todo)"
    assert plans_list.current_step({}) == "-"


def test_table_aligns_wide_characters() -> None:
    lines = plans_list.table([Row("tools", "a.md", plans_list.UNREADABLE)]).splitlines()
    assert plans_list.width(lines[0].split("プラン")[0]) == lines[1].index("a.md")


def _git(folder: Path, *args: str) -> None:
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
    subprocess.run(["git", "-C", str(folder), *identity, *args], check=True, capture_output=True)


def test_owners_come_from_each_remote(root: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    remote = tmp_path_factory.mktemp("remote")
    _git(remote, "init", "--bare")
    _plan(root / "plans/unreachable.md", "ready", a="todo")
    (root / "tools/.git").rmdir()
    for name in ("held", "released", "free"):
        _plan(root / f"tools/plans/{name}.md", "ready", a="todo")
    _git(root, "init", "-b", "one")
    _git(root / "tools", "init", "-b", "two")
    _git(root / "tools", "remote", "add", "origin", str(remote))
    _git(root / "tools", "commit", "--allow-empty", "-m", "x")
    for command, name in (("acquire", "held"), ("acquire", "released"), ("release", "released")):
        assert LOCKER.main([command, str(root / f"tools/plans/{name}.md")]) == 0

    rows, warnings = plans_list.with_owners(root, plans_list.collect(root, LINTER), LOCKER)

    assert {row.name: row.owner for row in rows} == {
        "unreachable.md": plans_list.UNKNOWN,
        "held.md": "two (0分)",
        "released.md": "-",
        "free.md": "-",
    }
    assert [warning.split(":")[0] for warning in warnings] == ["umbrella"]


def test_owner_column_appears_only_when_read() -> None:
    assert "着手者" not in plans_list.table([Row("tools", "a.md", "ready")])
    assert "着手者" in plans_list.table([Row("tools", "a.md", "ready", owner="-")])
