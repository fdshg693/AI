from __future__ import annotations

import subprocess
import sys
from pathlib import Path, PurePosixPath

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import precommit.__main__ as precommit  # noqa: E402
import repo_git  # noqa: E402
from check import check_yaml_keys as cyk  # noqa: E402
from check.check_yaml_keys import OrderedList  # noqa: E402

TOOLS = OrderedList("tools")
PATHS = OrderedList("local_configs", "path")


@pytest.fixture(autouse=True)
def _outside_a_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(repo_git.ORIGIN_ENV, raising=False)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "# only a comment\n",
        "a: 1\nb: {a: 1}\nc: [{a: 1}, {a: 2}]\n",
        "a: 1\n---\na: 2\n",
        "a: !Ref x\nb: !Sub {c: 1}\n",
        "x: &x {a: 1}\ny: &y {b: 1}\nz:\n  <<: *x\n  <<: *y\n  a: 2\n",
        "a: &a\n  self: *a\n",
        '1: int\n"1": string\n',
    ],
)
def test_files_without_duplicate_keys(text: str) -> None:
    assert cyk.check_text(text) == []


@pytest.mark.parametrize(
    ("text", "line"),
    [
        ("a: 1\nb: 2\na: 3\n", 3),
        ("a:\n  - b: 1\n    b: 2\n", 3),
        ('a: 1\n"a": 2\n', 2),
        ("a: 1\n---\nb: !Sub\n  a: 1\n  a: 2\n", 5),
    ],
)
def test_duplicate_key_is_reported_with_its_line(text: str, line: int) -> None:
    [(found, message)] = cyk.check_text(text)
    assert found == line
    assert "duplicate key" in message


def test_an_aliased_mapping_is_reported_once() -> None:
    assert len(cyk.check_text("x: &x {a: 1, a: 2}\ny: *x\n")) == 1


@pytest.mark.parametrize("content", ["a: [1\n", "a: *missing\n", b"a: \xff\n"])
def test_unreadable_yaml_is_a_violation(content: str | bytes) -> None:
    [(_, message)] = cyk.check_text(content)
    assert message.startswith("cannot be parsed")


def paths_yaml(*paths: str) -> str:
    return "local_configs:\n" + "".join(f"  - path: {path}\n" for path in paths)


def test_order_is_by_code_point() -> None:
    assert cyk.check_text(paths_yaml(".codex/x", "B", "a", "a/b"), PATHS) == []
    assert cyk.check_text("tools: {agent-logs: {}, agentflow: {}}\n", TOOLS) == []


@pytest.mark.parametrize(
    ("paths", "line", "place"),
    [
        (("b", "d", "e", "c"), 5, "`c` is out of order; it belongs right after `b`"),
        (("z", "a", "b", "c"), 2, "`z` is out of order; it belongs right after `c`"),
        (("b", "c", "a"), 4, "`a` is out of order; it belongs first"),
    ],
)
def test_only_the_misplaced_entry_is_reported(
    paths: tuple[str, ...], line: int, place: str
) -> None:
    assert cyk.check_text(paths_yaml(*paths), PATHS) == [(line, f"local_configs: {place}")]


def test_mapping_order_and_repeated_mapping_key() -> None:
    assert cyk.check_text("tools:\n  b: {}\n  c: {}\n  a: {}\n", TOOLS) == [
        (4, "tools: `a` is out of order; it belongs first")
    ]
    [(line, message)] = cyk.check_text("tools:\n  a: {}\n  b: {}\n  a: {}\n", TOOLS)
    assert (line, message) == (4, "duplicate key `a` (first on line 2)")


@pytest.mark.parametrize("paths", [("a", "a", "b"), ("a", "b", "a")])
def test_repeated_path_is_a_violation(paths: tuple[str, ...]) -> None:
    [(_, message)] = cyk.check_text(paths_yaml(*paths), PATHS)
    assert "`a` is also listed on line" in message


@pytest.mark.parametrize(
    ("text", "spec"),
    [
        ("", TOOLS),
        ("tools: [a]\n", TOOLS),
        ("local_configs: {a: 1}\n", PATHS),
        ("local_configs:\n  - example: a\n", PATHS),
    ],
)
def test_ordered_file_with_another_shape_is_a_violation(text: str, spec: OrderedList) -> None:
    [(_, message)] = cyk.check_text(text, spec)
    assert "must be" in message or "each entry needs" in message


def test_repository_lists_are_declared_and_sorted() -> None:
    for rel, spec in cyk.ORDERED_LISTS.items():
        assert cyk.check_text((cyk.REPO_ROOT / rel).read_bytes(), spec) == []


def test_precommit_runs_the_check_for_yaml_including_deletions_only() -> None:
    for path in ("a.yml", ".github/workflows/x.yaml", "registry/repo-tools.yaml"):
        selected = precommit.select(precommit.CHECK_TASKS, [PurePosixPath(path)], ".")
        assert "yaml-keys-check" in {task.name for task in selected}
    selected = precommit.select(precommit.CHECK_TASKS, [PurePosixPath("a.md")], ".")
    assert "yaml-keys-check" not in {task.name for task in selected}


def git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "protocol.file.allow=always", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


def init_repo(path: Path) -> None:
    path.mkdir(parents=True)
    git(path, "init", "-q")
    git(path, "config", "user.email", "test@example.com")
    git(path, "config", "user.name", "test")
    git(path, "config", "commit.gpgsign", "false")
    git(path, "config", "core.hooksPath", "/dev/null")


@pytest.fixture
def umbrella(tmp_path: Path) -> Path:
    """Umbrella with an unsorted registry list and a submodule with a duplicate key."""
    upstream = tmp_path / "upstream"
    init_repo(upstream)
    (upstream / "bad.yml").write_text("a: 1\na: 2\n", encoding="utf-8")
    git(upstream, "add", ".")
    git(upstream, "commit", "-q", "-m", "init")

    root = tmp_path / "umbrella"
    init_repo(root)
    (root / "registry").mkdir()
    (root / "registry/repo-tools.yaml").write_text("tools: {b: {}, a: {}}\n", encoding="utf-8")
    (root / "gone.yaml").write_text("a: 1\n", encoding="utf-8")
    git(root, "submodule", "add", "-q", str(upstream), "tools")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "init")
    return root


def test_outside_a_hook_every_tracked_file_is_checked(umbrella: Path) -> None:
    (umbrella / "gone.yaml").unlink()
    (umbrella / "untracked.yaml").write_text("a: 1\na: 2\n", encoding="utf-8")
    violations = cyk.check(umbrella)
    assert [violation.split(":")[0] for violation in violations] == [
        "registry/repo-tools.yaml",
        "tools/bad.yml",
    ]


def test_inside_a_hook_only_the_origins_staged_files_are_checked(
    umbrella: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sub = umbrella / "tools"
    (sub / "new.yaml").write_text("a: 1\na: 2\n", encoding="utf-8")
    git(sub, "add", "new.yaml")
    monkeypatch.setenv(repo_git.ORIGIN_ENV, "tools")
    assert cyk.check(umbrella) == ["tools/new.yaml:2: duplicate key `a` (first on line 1)"]

    # The umbrella has nothing but a deletion staged.
    git(umbrella, "rm", "-q", "gone.yaml")
    monkeypatch.setenv(repo_git.ORIGIN_ENV, ".")
    assert cyk.check(umbrella) == []
