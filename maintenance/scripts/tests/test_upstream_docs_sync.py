"""Pin what upstream-docs-sync's run_target prints, writes and records.

The generators are replaced by functions that edit a temporary repo, and
skill_dir is redirected so the real state/ is never touched.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[3] / "maintenance/plugin/skills/upstream-docs-sync/scripts"
)
sys.path.insert(0, str(SCRIPTS))

import refresh_and_diff as rad  # noqa: E402

HEAD = """\
upstream-docs-sync: demo (Demo docs)
- skills_dir: docs
- catalog: docs/CATALOG.md
- hint: look here
"""
GEN_OK = "- Generator gen/fetch.py: OK\n"
NO_FETCH = "- Fetch: skipped (--no-fetch); state not updated\n"


def out(key: str, *, glob: bool = False, volatile: str = r"^\s*fetched_at:.*$") -> rad.Output:
    return rad.Output(key, glob, (re.compile(volatile, re.MULTILINE),))


class Sandbox:
    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
        self.repo = root / "repo"
        self.repo.mkdir()
        self.state = root / "skill/state/demo"
        self.diff = self.repo / "temp/upstream-docs-sync/diff/demo"
        # The script writes paths with / on every OS.
        self.shown = self.diff.as_posix()
        self.capsys = capsys
        self.steps: dict[str, Callable[[], tuple[int, str] | None]] = {}
        self.ran: list[str] = []
        monkeypatch.setattr(rad, "skill_dir", lambda: root / "skill")
        monkeypatch.setattr(rad, "run_generator", self._generate)

    def _generate(self, generator: rad.Generator, repo_root: Path) -> rad.RunResult:
        assert repo_root == self.repo
        self.ran.append(generator.script.name)
        code, text = self.steps[generator.script.name]() or (0, "generator log")
        return rad.RunResult(generator, code, text)

    def write(self, relative: str, text: str) -> None:
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run(self, *outputs: rad.Output, fetch: bool = True, **steps) -> str:
        """Run the target; each keyword is a generator (``fetch_`` -> fetch.py)."""
        self.steps = {f"{name.rstrip('_')}.py": step for name, step in steps.items()}
        self.ran = []
        target = rad.Target(
            id="demo",
            label="Demo docs",
            skills_dir="docs",
            catalog="docs/CATALOG.md",
            hint="look here",
            generators=tuple(rad.Generator(self.repo / "gen" / n, ()) for n in self.steps),
            outputs=outputs,
        )
        assert rad.run_target(target, self.repo, fetch) == 0
        return self.capsys.readouterr().out

    def recorded(self) -> dict[str, str]:
        return contents(self.state)

    def written(self) -> dict[str, str]:
        return contents(self.diff)


def contents(folder: Path) -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in folder.glob("*")}


@pytest.fixture
def box(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> Sandbox:
    return Sandbox(tmp_path, monkeypatch, capsys)


A_DIFF = """\
--- before/docs/a.md
+++ after/docs/a.md
@@ -1,2 +1,2 @@
 
-one
+two
"""


def one_diff(box: Sandbox, name: str, size: int) -> str:
    """The stdout tail of a run that wrote exactly one diff."""
    return (
        f"- Diff folder: {box.shown}/ (1 file(s), {size}B)\n"
        f"  - {name} ({size}B)\n"
        f"- Index: {box.shown}/_index.tsv\n"
        "- Bundles: 1 (one summarizing subagent per bundle file)\n"
        f"  - {box.shown}/_bundle-01.txt (1 file(s), {size}B)\n"
        "- Semantic changes: yes\n"
    )


def no_diff(box: Sandbox) -> str:
    return f"- Diff folder: {box.shown}/ (0 file(s), 0B)\n- Semantic changes: no\n"


def test_first_run_without_earlier_output_only_creates_the_baseline(box: Sandbox) -> None:
    stdout = box.run(
        out("docs/a.md"), out("docs/never.md"), fetch_=lambda: box.write("docs/a.md", "one\n")
    )

    assert stdout == (
        HEAD + GEN_OK + "- Baseline created: 1 file(s) had no earlier output; no diff for them\n"
        "  - docs/a.md\n" + no_diff(box)
    )
    assert box.recorded() == {"docs-a-md.snapshot": "one\n", "manifest.txt": ""}
    assert box.written() == {}


def test_first_run_diffs_against_output_that_existed_before_the_fetch(box: Sandbox) -> None:
    box.write("docs/a.md", "fetched_at: 1\none\n")

    stdout = box.run(
        out("docs/a.md"), fetch_=lambda: box.write("docs/a.md", "fetched_at: 2\ntwo\n")
    )

    assert stdout == HEAD + GEN_OK + one_diff(box, "a-md.diff", len(A_DIFF))
    assert box.written() == {
        "a-md.diff": A_DIFF,
        "_bundle-01.txt": f"{box.shown}/a-md.diff\n",
        "_index.tsv": (
            "bundle\tbytes\tlines\tdiff\toutput\n"
            f"01\t{len(A_DIFF)}\t6\ttemp/upstream-docs-sync/diff/demo/a-md.diff\tdocs/a.md\n"
        ),
    }
    assert box.recorded() == {"docs-a-md.snapshot": "\ntwo\n", "manifest.txt": ""}


def test_second_run_reports_only_the_changed_output(box: Sandbox) -> None:
    outputs = (out("docs/a.md"), out("docs/b.md"))

    def fetch(stamp: int, a: str) -> None:
        box.write("docs/a.md", f"fetched_at: {stamp}\n{a}\n")
        box.write("docs/b.md", f"fetched_at: {stamp}\nsame\n")

    box.run(*outputs, fetch_=lambda: fetch(1, "one"))
    # An edit made outside this script does not move the baseline.
    box.write("docs/a.md", "edited elsewhere\n")
    stdout = box.run(*outputs, fetch_=lambda: fetch(2, "two"))

    assert stdout == HEAD + GEN_OK + one_diff(box, "a-md.diff", len(A_DIFF))
    assert box.written()["a-md.diff"] == A_DIFF
    assert box.recorded() == {
        "docs-a-md.snapshot": "\ntwo\n",
        "docs-b-md.snapshot": "\nsame\n",
        "manifest.txt": "",
    }

    # Only the time line changes: no diff, and the previous files are gone.
    assert box.run(*outputs, fetch_=lambda: fetch(3, "two")) == HEAD + GEN_OK + no_diff(box)
    assert box.written() == {}


def test_no_fetch_reports_the_diff_but_keeps_the_state(box: Sandbox) -> None:
    outputs = (out("docs/a.md"), out("docs/pages/*.md", glob=True))
    box.write("docs/pages/x.md", "x\n")
    box.run(*outputs, fetch_=lambda: box.write("docs/a.md", "fetched_at: 1\none\n"))
    recorded = box.recorded()
    box.write("docs/a.md", "fetched_at: 2\ntwo\n")

    stdout = box.run(*outputs, fetch=False, fetch_=lambda: pytest.fail("generator ran"))

    assert stdout == HEAD + NO_FETCH + one_diff(box, "a-md.diff", len(A_DIFF))
    assert box.recorded() == recorded


def test_no_fetch_on_the_first_run_creates_no_state(box: Sandbox) -> None:
    box.write("docs/a.md", "one\n")

    assert box.run(out("docs/a.md"), fetch=False) == HEAD + NO_FETCH + no_diff(box)
    assert not box.state.exists()


def test_failed_generator_keeps_the_state_and_runs_the_rest(box: Sandbox) -> None:
    outputs = (out("docs/a.md"), out("docs/pages/*.md", glob=True))
    box.run(*outputs, fetch_=lambda: box.write("docs/a.md", "fetched_at: 1\none\n"))
    recorded = box.recorded()
    log = "\n".join(f"log {n}" for n in range(1, 23))

    stdout = box.run(
        *outputs,
        broken=lambda: (3, log),
        silent=lambda: (1, ""),
        fetch_=lambda: box.write("docs/a.md", "fetched_at: 2\ntwo\n"),
    )

    assert box.ran == ["broken.py", "silent.py", "fetch.py"]
    assert stdout == (
        HEAD
        + "- Generator gen/broken.py: FAILED (3)\n    ... (2 earlier line(s) omitted)\n"
        + "".join(f"    log {n}\n" for n in range(3, 23))
        + "- Generator gen/silent.py: FAILED (1)\n"
        + GEN_OK
        + "- State: not updated because a generator failed\n"
        + one_diff(box, "a-md.diff", len(A_DIFF))
    )
    assert box.recorded() == recorded


def test_failed_first_run_says_the_baseline_would_be_created(box: Sandbox) -> None:
    def fetch() -> tuple[int, str]:
        box.write("docs/a.md", "one\n")
        return 1, "boom"

    assert box.run(out("docs/a.md"), fetch_=fetch) == (
        HEAD + "- Generator gen/fetch.py: FAILED (1)\n    boom\n"
        "- State: not updated because a generator failed\n"
        "- Baseline would be created (state not updated): "
        "1 file(s) had no earlier output; no diff for them\n"
        "  - docs/a.md\n" + no_diff(box)
    )
    assert not box.state.exists()


def test_glob_reports_added_and_vanished_files(box: Sandbox) -> None:
    pages = out("docs/pages/*.md", glob=True)

    def first() -> None:
        box.write("docs/pages/keep.md", "keep\n")
        box.write("docs/pages/old.md", "old\n")

    box.run(pages, fetch_=first)
    assert box.recorded()["manifest.txt"] == (
        "docs/pages/*.md\tdocs/pages/keep.md\ndocs/pages/*.md\tdocs/pages/old.md\n"
    )

    # Deleted between the runs, so only the manifest still knows about it.
    (box.repo / "docs/pages/old.md").unlink()
    stdout = box.run(pages, fetch_=lambda: box.write("docs/pages/new.md", "new\n"))

    added = "--- before/docs/pages/new.md\n+++ after/docs/pages/new.md\n@@ -0,0 +1 @@\n+new\n"
    deleted = "--- before/docs/pages/old.md\n+++ after/docs/pages/old.md\n@@ -1 +0,0 @@\n-old\n"
    total = len(added) + len(deleted)
    assert stdout == (
        HEAD + GEN_OK + f"- Diff folder: {box.shown}/ (2 file(s), {total}B)\n"
        f"  - pages-new-md.diff ({len(added)}B)\n"
        f"  - pages-old-md.diff ({len(deleted)}B)\n"
        f"- Index: {box.shown}/_index.tsv\n"
        "- Bundles: 1 (one summarizing subagent per bundle file)\n"
        f"  - {box.shown}/_bundle-01.txt (2 file(s), {total}B)\n"
        "- Semantic changes: yes\n"
    )
    assert box.written()["pages-new-md.diff"] == added
    assert box.written()["pages-old-md.diff"] == deleted
    assert box.recorded() == {
        "docs-pages-keep-md.snapshot": "keep\n",
        "docs-pages-new-md.snapshot": "new\n",
        "manifest.txt": (
            "docs/pages/*.md\tdocs/pages/keep.md\ndocs/pages/*.md\tdocs/pages/new.md\n"
        ),
    }


def test_first_declared_output_decides_the_volatile_lines(box: Sandbox) -> None:
    outputs = (
        out("docs/a.md", volatile=r"^stamp:.*$"),
        out("docs/*.md", glob=True, volatile=r"^other:.*$"),
    )
    box.run(*outputs, fetch_=lambda: box.write("docs/a.md", "stamp: 1\nother: 1\n"))

    box.run(*outputs, fetch_=lambda: box.write("docs/a.md", "stamp: 2\nother: 1\n"))
    assert box.written() == {}

    box.run(*outputs, fetch_=lambda: box.write("docs/a.md", "stamp: 2\nother: 2\n"))
    assert "a-md.diff" in box.written()
    # The file belongs to the fixed path, so the glob has nothing to record.
    assert box.recorded()["manifest.txt"] == ""


SPLIT_STDOUT = """\
- Diff folder: {diff}/ (5 file(s), 956B)
  - huge-md.part01.diff (217B)
  - huge-md.part02.diff (218B)
  - huge-md.part03.diff (209B)
  - split-md.part01.diff (210B)
  - split-md.part02.diff (102B)
- Index: {diff}/_index.tsv
- Bundles: 2 (one summarizing subagent per bundle file)
  - {diff}/_bundle-01.txt (1 file(s), 210B)
  - {diff}/_bundle-02.txt (1 file(s), 102B)
- Oversize (not bundled; ask the user before summarizing): docs/huge.md (514B, 3 part(s))
- Semantic changes: yes
"""
SPLIT_INDEX = """\
bundle\tbytes\tlines\tdiff\toutput
-\t217\t20\ttemp/upstream-docs-sync/diff/demo/huge-md.part01.diff\tdocs/huge.md
-\t218\t20\ttemp/upstream-docs-sync/diff/demo/huge-md.part02.diff\tdocs/huge.md
-\t209\t19\ttemp/upstream-docs-sync/diff/demo/huge-md.part03.diff\tdocs/huge.md
01\t210\t19\ttemp/upstream-docs-sync/diff/demo/split-md.part01.diff\tdocs/split.md
02\t102\t7\ttemp/upstream-docs-sync/diff/demo/split-md.part02.diff\tdocs/split.md
"""
MANY_STDOUT = (
    """\
- Diff folder: {diff}/ (15 file(s), 2KB)
  largest 5 bundled of 15 (Oversize parts excluded; all in _index.tsv):
  - pages-p12-md.diff (135B)
  - pages-p11-md.diff (134B)
  - pages-p10-md.diff (133B)
  - pages-p09-md.diff (132B)
  - pages-p08-md.diff (131B)
- Index: {diff}/_index.tsv
- Bundles: 12 (one summarizing subagent per bundle file)
"""
    + "".join(f"  - {{diff}}/_bundle-{n:02d}.txt (1 file(s), {123 + n}B)\n" for n in range(1, 11))
    + """\
  ... 2 more (_bundle-*.txt)
- Oversize (not bundled; ask the user before summarizing): docs/huge.md (514B, 3 part(s))
- Semantic changes: yes
"""
)


def numbered(count: int) -> str:
    return "".join(f"line {n:02d}\n" for n in range(1, count + 1))


def test_large_diffs_are_split_and_oversize_ones_are_not_bundled(
    box: Sandbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rad, "PIECE_BYTES", 200)
    monkeypatch.setattr(rad, "OVERSIZE_BYTES", 400)
    outputs = (out("docs/huge.md"), out("docs/split.md"))
    box.write("docs/huge.md", "")
    box.write("docs/split.md", "")

    def fetch() -> None:
        box.write("docs/huge.md", numbered(50))
        box.write("docs/split.md", numbered(20))

    stdout = box.run(*outputs, fetch_=fetch)

    assert stdout == HEAD + GEN_OK + SPLIT_STDOUT.format(diff=box.shown)
    written = box.written()
    assert written.pop("_index.tsv") == SPLIT_INDEX
    assert written.pop("_bundle-01.txt") == f"{box.shown}/split-md.part01.diff\n"
    assert written.pop("_bundle-02.txt") == f"{box.shown}/split-md.part02.diff\n"
    assert sorted(written) == [
        *(f"huge-md.part{n:02d}.diff" for n in range(1, 4)),
        "split-md.part01.diff",
        "split-md.part02.diff",
    ]
    added = [
        line[1:]
        for name in ("split-md.part01.diff", "split-md.part02.diff")
        for line in written[name].splitlines(keepends=True)[3:]
    ]
    assert "".join(added) == numbered(20)


def test_many_pieces_list_only_the_largest_bundled_ones(
    box: Sandbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rad, "PIECE_BYTES", 200)
    monkeypatch.setattr(rad, "OVERSIZE_BYTES", 400)
    outputs = (out("docs/huge.md"), out("docs/pages/*.md", glob=True))
    box.write("docs/huge.md", "")

    def fetch() -> None:
        box.write("docs/huge.md", numbered(50))
        for n in range(1, 13):
            box.write(f"docs/pages/p{n:02d}.md", "x" * (50 + n) + "\n")

    # p01..p12 must be diffed, so give the target a state before they appear.
    box.run(*outputs, fetch_=lambda: None)
    stdout = box.run(*outputs, fetch_=fetch)

    assert stdout == HEAD + GEN_OK + MANY_STDOUT.format(diff=box.shown)


def test_stale_files_are_cleared_for_this_target_only(box: Sandbox) -> None:
    box.write("docs/a.md", "one\n")
    other = box.diff.parent / "other"
    for folder in (box.diff, other):
        folder.mkdir(parents=True)
        for name in ("old.diff", "_index.tsv", "_bundle-07.txt", "notes.txt"):
            (folder / name).write_text("stale", encoding="utf-8")

    box.run(out("docs/a.md"), fetch_=lambda: None)

    assert sorted(box.written()) == ["notes.txt"]
    assert sorted(contents(other)) == ["_bundle-07.txt", "_index.tsv", "notes.txt", "old.diff"]
