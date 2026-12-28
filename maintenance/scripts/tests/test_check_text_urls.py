from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import repo_git  # noqa: E402
from check import check_text_links, check_text_urls  # noqa: E402

PACKAGE = check_text_links.TEXTGRAPH / "textgraph"
DEAD = {"source": "a.md", "line": 3, "url": "https://a.dev/old", "reason": "HTTP 404"}
UNSURE = {"source": "b.md", "line": 5, "url": "https://b.dev/", "reason": "HTTP 429"}


@pytest.fixture
def umbrella(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository whose ``tools/textgraph`` is a stand-in written by :func:`_answer`."""
    for name in repo_git._LOCAL_GIT_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(check_text_urls, "REPO_ROOT", tmp_path)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / PACKAGE).mkdir(parents=True)
    (tmp_path / PACKAGE / "__init__.py").touch()
    return tmp_path


def _fake(root: Path, code: str) -> None:
    (root / PACKAGE / "__main__.py").write_text(code, encoding="utf-8")


def _answer(root: Path, findings: list[object], unverified: list[object]) -> None:
    """Print the result as textgraph does, and record how it was called."""
    data = json.dumps({"findings": findings, "unverified": unverified, "checked": 2})
    _fake(
        root,
        "import json, os, pathlib, sys\n"
        f"pathlib.Path({str(root / 'call.json')!r}).write_text(json.dumps("
        "[sys.argv[1:], os.getcwd(), os.environ.get('GIT_INDEX_FILE')]))\n"
        f"print({data!r})\n"
        f"sys.exit({1 if findings else 0})\n",
    )


def _call(root: Path) -> tuple[list[str], Path, str | None]:
    args, cwd, index = json.loads((root / "call.json").read_text(encoding="utf-8"))
    return args, Path(cwd).resolve(), index


def test_no_dead_url_passes_silently(umbrella: Path, capfd: pytest.CaptureFixture[str]) -> None:
    _answer(umbrella, [], [])
    assert check_text_urls.main(["--origin", str(umbrella)]) == 0
    assert capfd.readouterr().err == ""


def test_a_dead_url_stops_the_commit(umbrella: Path, capfd: pytest.CaptureFixture[str]) -> None:
    _answer(umbrella, [DEAD], [UNSURE])
    assert check_text_urls.main(["--origin", str(umbrella)]) == 1
    err = capfd.readouterr().err
    assert "\na.md:3: https://a.dev/old -> HTTP 404\n" in err
    assert "adds 1 dead URL(s)" in err


def test_an_unverified_url_only_warns(umbrella: Path, capfd: pytest.CaptureFixture[str]) -> None:
    _answer(umbrella, [], [UNSURE])
    assert check_text_urls.main(["--origin", str(umbrella)]) == 0
    err = capfd.readouterr().err
    assert "warning: URL not verified: b.md:5: https://b.dev/ -> HTTP 429" in err


@pytest.mark.parametrize(
    "code",
    [
        "def broken(:\n",
        "raise RuntimeError('boom')\n",
        "print('{}')\n",
        'print(\'{"findings": [], "unverified": 1}\')\n',
        None,
    ],
    ids=["syntax", "crash", "no-keys", "wrong-type", "missing"],
)
def test_a_broken_textgraph_only_warns(
    umbrella: Path, capfd: pytest.CaptureFixture[str], code: str | None
) -> None:
    if code is None:
        (umbrella / "tools").rename(umbrella / "gone")
    else:
        _fake(umbrella, code)
    assert check_text_urls.main(["--origin", str(umbrella)]) == 0
    assert "warning: URLs were not checked" in capfd.readouterr().err


def test_a_hanging_textgraph_only_warns(
    umbrella: Path, capfd: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(check_text_links, "HOOK_TIMEOUT_SECONDS", 0.5)
    _fake(umbrella, "import time\ntime.sleep(30)\n")
    assert check_text_urls.main(["--origin", str(umbrella)]) == 0
    assert "warning: URLs were not checked" in capfd.readouterr().err


def test_textgraph_gives_up_before_it_is_killed() -> None:
    assert check_text_urls.TIME_LIMIT_SECONDS < check_text_links.HOOK_TIMEOUT_SECONDS


def test_the_staged_change_of_the_committing_repository_is_checked(
    umbrella: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sub = umbrella / "sub"
    (sub / "docs").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=sub, check=True)
    (umbrella / ".gitmodules").write_text('[submodule "sub"]\n\tpath = sub\n', encoding="utf-8")
    index = str(sub / ".git" / "next-index-1.lock")
    monkeypatch.setenv("GIT_INDEX_FILE", index)
    _answer(umbrella, [], [])
    assert check_text_urls.main(["--origin", str(sub / "docs")]) == 0
    args, cwd, used_index = _call(umbrella)
    assert args[:3] == ["urls", "--staged", "--json"]
    assert args[args.index("--time-limit") + 1] == str(check_text_urls.TIME_LIMIT_SECONDS)
    assert cwd == sub.resolve()
    assert used_index == index


def test_without_origin_everything_is_checked_and_arguments_are_passed_on(
    umbrella: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The variable set by `precommit` must not turn a manual run into a hook run.
    monkeypatch.setenv(repo_git.ORIGIN_ENV, repo_git.UMBRELLA)
    _answer(umbrella, [DEAD], [])
    assert check_text_urls.main(["--diff", "main...", "docs"]) == 1
    assert _call(umbrella)[0] == ["urls", "--recurse-submodules", "--diff", "main...", "docs"]
