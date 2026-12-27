"""Rerun the commit-boundary cases through the real hooks in a throwaway clone.

A manual script, not a pytest module. Unlike test_precommit_boundary.py (trimmed
lefthook configs), this clones the umbrella and its submodules from the local
checkout, overlays the umbrella's uncommitted maintenance/ and lefthook.yml
changes, installs the real lefthook.yml / maintenance/lefthook/submodule.yml
(preflight, parallel fix jobs, formatters, checks; every task goes through
`just`), and runs each case with `git commit` (the wrapper_* cases through the
committing skill's commit.py). Every case starts from the same reset state.

Submodule changes are not overlaid: commit them and stage/commit the umbrella's
pointer first (the clone uses the umbrella's HEAD).

Usage (from the umbrella root):
  uv run --frozen python maintenance/scripts/tests/real_hooks.py <abs workdir> [--setup] [case ...]
--setup (re)creates <workdir>/real (clone, overlay, uv sync, pnpm install --offline,
lefthook install). The workdir must be outside the repository. On Windows use a
short one (e.g. C:/rh): a long path makes the clone fail with "Filename too long".
The pointer_* and *_pointer_* cases may need the network (`uv lock`).
"""

from __future__ import annotations

import io
import os
import re
import shutil
import stat
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

AI = Path(__file__).resolve().parents[3]
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PRECOMMIT_"))}
ENV.update(NO_COLOR="1", LEFTHOOK_QUIET="meta,summary,success,execution_info,skips")
SUBS = (
    "agent-compat",
    "chat-skills",
    "experiments",
    "infra",
    "mcps",
    "site",
    "skills",
    "templates",
    "tools",
    "workflow",
)
TOOL = "azspeech"  # tools/azspeech, a registered Python tool
OTHER = "web-research/grepapp"
SKILL = "skills/plugins/coding/skills/brainstorming/SKILL.md"
WRAPPER = "maintenance/plugin/skills/committing/scripts/commit.py"
FAILURES: list[str] = []


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def append(path: Path, text: str) -> None:
    write(path, read(path) + text)


def run(
    cwd: Path, *cmd: str, check: bool = True, env: dict[str, str] = ENV
) -> subprocess.CompletedProcess[str]:
    # Decode explicitly instead of setting PYTHONUTF8, which the hooks would inherit.
    r = subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env
    )
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd} in {cwd}: {r.stderr}{r.stdout}")
    return r


def git(cwd: Path, *args: str, check: bool = True) -> str:
    return run(cwd, "git", "-c", "protocol.file.allow=always", *args, check=check).stdout


def _make_writable_and_retry(func: Callable[[str], object], path: str, _: BaseException) -> None:
    """git objects are read-only, which stops shutil.rmtree on Windows."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def setup(root: Path) -> None:
    if root.exists():
        shutil.rmtree(root, onexc=_make_writable_and_retry)
    git(root.parent, "clone", "-q", str(AI), root.name)
    for s in SUBS:
        git(root, "config", f"submodule.{s}.url", str(AI / s))
    git(root, "submodule", "update", "--init", "-q")
    # Bytes: text mode would turn the patch's LF into CRLF on Windows.
    patch = subprocess.run(
        ["git", "diff", "HEAD", "--binary", "--", "lefthook.yml", "maintenance"],
        cwd=AI,
        env=ENV,
        capture_output=True,
        check=True,
    ).stdout
    if patch:
        subprocess.run(["git", "apply"], cwd=root, input=patch, check=True)
    others = git(AI, "ls-files", "-z", "--others", "--exclude-standard", "--", "maintenance")
    for rel in filter(None, others.split("\0")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(AI / rel, root / rel)
    git(root, "switch", "-q", "-c", "work")
    for s in SUBS:
        git(root / s, "switch", "-q", "-c", "work")
    for repo in (root, *(root / s for s in SUBS)):
        for k, v in (
            ("user.email", "t@example.com"),
            ("user.name", "t"),
            ("commit.gpgsign", "false"),
        ):
            git(repo, "config", k, v)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "chore: overlay", "--no-verify", "--allow-empty")
    run(root, "uv", "sync", "-q")
    run(root, "pnpm", "install", "--offline", "--frozen-lockfile")
    run(root, "lefthook", "install")
    for s in SUBS:
        run(root / s, "lefthook", "install")


def reset(root: Path) -> None:
    for repo in (root, *(root / s for s in SUBS)):
        if not (repo / ".git").exists():
            continue
        for lock in ("index.lock",):
            p = Path(git(repo, "rev-parse", "--absolute-git-dir").strip()) / lock
            p.unlink(missing_ok=True)
        git(repo, "reset", "-q", "--hard")
        git(repo, "clean", "-fdq")
    git(root, "submodule", "update", "--init", "-q")


def heads(root: Path) -> dict[str, str]:
    return {s: git(root / s, "rev-parse", "HEAD").strip() for s in ("", *SUBS)}


def snap(root: Path) -> dict[str, str]:
    """index + working-tree state of every repository (ignoring gitlinks).

    The umbrella's uv.lock is a separate key, so that it is checked even when
    the umbrella itself is expected to change.
    """
    out = {}
    for s in ("", *SUBS):
        repo = root / s
        ex = (":(exclude)uv.lock",) if not s else ()
        out[s or "umbrella"] = (
            git(repo, "status", "--porcelain", "--ignore-submodules=all", "--", ".", *ex)
            + git(repo, "diff", "--cached", "--ignore-submodules=all", "--", ".", *ex)
            + git(repo, "diff", "--ignore-submodules=all", "--", ".", *ex)
        )
    out["uv.lock"] = git(root, "diff", "HEAD", "--", "uv.lock")
    return out


def commit(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run(repo, "git", "commit", "-q", "-m", "test: case", *args, check=False)


def ver(repo: Path, rev: str | None, rel: str) -> str:
    text = read(repo / rel) if rev is None else git(repo, "show", f"{rev}:{rel}")
    return next(x for x in text.splitlines() if x.startswith("version")).split('"')[1]


def expect(name: str, cond: bool, detail: str = "") -> None:
    print(
        f"    {'ok ' if cond else 'NG '} {name}" + (f" — {detail}" if detail and not cond else "")
    )
    if not cond:
        FAILURES.append(f"{CURRENT}: {name}")


def tail(r: subprocess.CompletedProcess[str]) -> str:
    return (r.stdout + r.stderr).strip()[-1500:]


def expect_lockable(name: str, r: subprocess.CompletedProcess[str]) -> None:
    """expect() for a commit that runs `uv lock`: tell a network failure from a hook bug."""
    if r.returncode != 0 and "uv lock failed" in r.stdout + r.stderr:
        name += " (`uv lock` failed; is the network down?)"
    expect(name, r.returncode == 0, tail(r))


def unchanged(before: dict[str, str], after: dict[str, str], *except_: str) -> None:
    diff = [k for k in before if k not in except_ and before[k] != after[k]]
    expect(
        f"other repositories and uv.lock unchanged (except {', '.join(except_) or 'none'})",
        not diff,
        f"changed: {diff}",
    )


def touch_tool(root: Path, tool: str = TOOL, name: str = "touch.py") -> Path:
    p = root / "tools" / tool / name
    # Differs per HEAD: a pointer-update case leaves the previous touch committed.
    write(p, f'x = "{git(root / "tools", "rev-parse", "HEAD").strip()}"\n')
    return p


def edit_skill(path: Path) -> None:
    """Append a line and bump meta.version (skill-version-bump-check requires it)."""
    text = read(path) + "\nx\n"
    m = re.search(r"^(\s+version: )(\d+)\.(\d+)\.(\d+)", text, re.M)
    if m:
        text = text[: m.start()] + f"{m[1]}{m[2]}.{m[3]}.{int(m[4]) + 1}" + text[m.end() :]
    write(path, text)


# --- cases -------------------------------------------------------------------


def case_normal(root: Path) -> None:
    t = root / "tools"
    base = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    touch_tool(root)
    git(t, "add", f"{TOOL}/touch.py")
    before = snap(root)
    r = commit(t)
    expect("commit succeeds", r.returncode == 0, tail(r))
    expect("bump in the same commit", ver(t, "HEAD", f"{TOOL}/pyproject.toml") != base)
    expect(
        "tools clean afterwards",
        git(t, "status", "--porcelain") == "",
        git(t, "status", "--porcelain"),
    )
    unchanged(before, snap(root), "tools")


def case_cross_from_submodule(root: Path) -> None:
    t = root / "tools"
    touch_tool(root, OTHER)
    git(t, "add", f"{OTHER}/touch.py")
    append(root / "site/README.md", "\nx\n")
    git(root / "site", "add", "README.md")
    before = snap(root)
    r = commit(root / "site")
    expect("site commit succeeds", r.returncode == 0, tail(r))
    unchanged(before, snap(root), "site")


def case_cross_from_umbrella(root: Path) -> None:
    t = root / "tools"
    touch_tool(root, OTHER)
    git(t, "add", f"{OTHER}/touch.py")
    p = root / "CONTRIBUTING.md"
    append(p, "\nx\n")
    git(root, "add", "CONTRIBUTING.md")
    before = snap(root)
    r = commit(root)
    expect("umbrella commit succeeds", r.returncode == 0, tail(r))
    unchanged(before, snap(root), "umbrella")


def case_concurrent(root: Path) -> None:
    t = root / "tools"
    touch_tool(root, OTHER)
    git(t, "add", f"{OTHER}/touch.py")
    append(root / "site/README.md", "\nx\n")
    git(root / "site", "add", "README.md")
    p = root / "CONTRIBUTING.md"
    append(p, "\nx\n")
    git(root, "add", "CONTRIBUTING.md")
    before = snap(root)
    results: dict[str, subprocess.CompletedProcess[str]] = {}
    th = [
        threading.Thread(target=lambda k=k, r=r: results.__setitem__(k, commit(r)))
        for k, r in (("site", root / "site"), ("umbrella", root))
    ]
    [x.start() for x in th]
    [x.join() for x in th]
    for k, r in results.items():
        expect(f"{k} commit succeeds", r.returncode == 0, tail(r))
    unchanged(before, snap(root), "site", "umbrella")


def case_other_index_locked(root: Path) -> None:
    t = root / "tools"
    touch_tool(root, OTHER)
    git(t, "add", f"{OTHER}/touch.py")
    lock = Path(git(t, "rev-parse", "--absolute-git-dir").strip()) / "index.lock"
    write(lock, "")
    append(root / "site/README.md", "\nx\n")
    git(root / "site", "add", "README.md")
    before = snap(root)
    r = commit(root / "site")
    lock.unlink()
    expect("site commit succeeds while tools/index.lock exists", r.returncode == 0, tail(r))
    unchanged(before, snap(root), "site")


def _unstaged_manifest(root: Path) -> tuple[Path, str]:
    t = root / "tools"
    touch_tool(root)
    git(t, "add", f"{TOOL}/touch.py")
    m = t / TOOL / "pyproject.toml"
    # A comment, not a dependency: `uv run` in the hook resolves the workspace from
    # the working tree, so an unresolvable dependency fails before precommit runs.
    edited = read(m) + "# unstaged-edit\n"
    write(m, edited)
    return m, edited


def case_unstaged_manifest_change(root: Path) -> None:
    t = root / "tools"
    m, edited = _unstaged_manifest(root)
    h, before = heads(root), snap(root)
    r = commit(t)
    expect("stops", r.returncode != 0)
    expect("message names unstaged changes", "unstaged changes" in tail(r), tail(r))
    expect("no commit", heads(root) == h)
    expect("nothing written anywhere", snap(root) == before)
    expect("manifest edit kept", read(m) == edited)
    # rerun after the user stages the manifest edit: the bump goes in with it
    git(t, "add", f"{TOOL}/pyproject.toml")
    r = commit(t)
    expect("rerun after staging succeeds", r.returncode == 0, tail(r))
    head = git(t, "show", f"HEAD:{TOOL}/pyproject.toml")
    expect(
        "rerun commit has the edit and one bump",
        "unstaged-edit" in head
        and ver(t, "HEAD", f"{TOOL}/pyproject.toml") != ver(t, "HEAD~1", f"{TOOL}/pyproject.toml"),
    )


def case_partial_manifest(root: Path) -> None:
    t = root / "tools"
    touch_tool(root)
    m = t / TOOL / "pyproject.toml"
    orig = read(m)
    staged = orig.replace("[project]\n", '[project]\nkeywords = ["staged"]\n', 1)
    write(m, staged)
    git(t, "add", f"{TOOL}/touch.py", f"{TOOL}/pyproject.toml")
    write(m, staged + "# unstaged-edit\n")
    r = commit(t)
    expect("commit succeeds", r.returncode == 0, tail(r))
    head = git(t, "show", f"HEAD:{TOOL}/pyproject.toml")
    expect(
        "staged hunk + bump committed, unstaged hunk not",
        '"staged"' in head
        and "unstaged-edit" not in head
        and ver(t, "HEAD", f"{TOOL}/pyproject.toml") != ver(t, "HEAD~1", f"{TOOL}/pyproject.toml"),
    )
    expect("unstaged hunk kept in working tree", "unstaged-edit" in read(m))


def case_staged_bump_reverted_in_wt(root: Path) -> None:
    t = root / "tools"
    touch_tool(root)
    m = t / TOOL / "pyproject.toml"
    orig = read(m)
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    write(m, orig.replace(f'version = "{cur}"', 'version = "9.0.0"', 1))
    git(t, "add", f"{TOOL}/touch.py", f"{TOOL}/pyproject.toml")
    write(m, orig)
    r = commit(t)
    expect("commit succeeds", r.returncode == 0, tail(r))
    expect("HEAD has the staged manual bump", ver(t, "HEAD", f"{TOOL}/pyproject.toml") == "9.0.0")
    expect("working tree keeps the old version", ver(t, None, f"{TOOL}/pyproject.toml") == cur)


def case_manual_bump_unstaged(root: Path) -> None:
    t = root / "tools"
    touch_tool(root)
    git(t, "add", f"{TOOL}/touch.py")
    m = t / TOOL / "pyproject.toml"
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    write(m, read(m).replace(f'version = "{cur}"', 'version = "9.0.0"', 1))
    h = heads(root)
    r = commit(t)
    expect("stops", r.returncode != 0)
    expect("no commit", heads(root) == h)
    expect(
        "index and working tree untouched",
        ver(t, "", f"{TOOL}/pyproject.toml") == cur
        and ver(t, None, f"{TOOL}/pyproject.toml") == "9.0.0",
    )


def case_manual_bump_staged(root: Path) -> None:
    t = root / "tools"
    touch_tool(root)
    m = t / TOOL / "pyproject.toml"
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    write(m, read(m).replace(f'version = "{cur}"', 'version = "9.0.0"', 1))
    git(t, "add", TOOL)
    r = commit(t)
    expect("commit succeeds", r.returncode == 0, tail(r))
    expect(
        "manual bump respected (no extra bump)", ver(t, "HEAD", f"{TOOL}/pyproject.toml") == "9.0.0"
    )


def case_commit_all(root: Path) -> None:
    t = root / "tools"
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    append(t / TOOL / "README.md", "\nx\n")
    r = commit(t, "-a")
    expect("commit -a succeeds", r.returncode == 0, tail(r))
    expect(
        "bumped once",
        ver(t, "HEAD", f"{TOOL}/pyproject.toml") != cur
        and ver(t, "HEAD~1", f"{TOOL}/pyproject.toml") == cur,
    )
    expect(
        "tools clean afterwards",
        git(t, "status", "--porcelain") == "",
        git(t, "status", "--porcelain"),
    )


def case_commit_include(root: Path) -> None:
    t = root / "tools"
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    append(t / TOOL / "README.md", "\nx\n")
    r = commit(t, "-i", f"{TOOL}/README.md")
    expect("commit -i succeeds", r.returncode == 0, tail(r))
    expect("bumped", ver(t, "HEAD", f"{TOOL}/pyproject.toml") != cur)
    expect(
        "tools clean afterwards",
        git(t, "status", "--porcelain") == "",
        git(t, "status", "--porcelain"),
    )


def case_commit_paths(root: Path) -> None:
    t = root / "tools"
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    append(t / TOOL / "README.md", "\nx\n")
    h = heads(root)
    r = commit(t, "--", f"{TOOL}/README.md")
    expect("stops", r.returncode != 0)
    expect("message names path-limited commit", "path-limited commit" in tail(r), tail(r))
    expect("no commit", heads(root) == h)
    expect(
        "no MM state",
        ver(t, "", f"{TOOL}/pyproject.toml") == cur
        and ver(t, None, f"{TOOL}/pyproject.toml") == cur,
    )
    # a path-limited commit that needs no write still works
    p = root / "site/README.md"
    append(p, "\nx\n")
    r = commit(root / "site", "--", "README.md")
    expect("path-limited commit without writes succeeds", r.returncode == 0, tail(r))


def case_delete_tool_file(root: Path) -> None:
    t = root / "tools"
    touch_tool(root)
    git(t, "add", f"{TOOL}/touch.py")
    git(t, "commit", "-q", "-m", "test: seed", "--no-verify")
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    git(t, "rm", "-q", f"{TOOL}/touch.py")
    r = commit(t)
    expect("deletion-only commit succeeds", r.returncode == 0, tail(r))
    expect("no bump for a deletion", ver(t, "HEAD", f"{TOOL}/pyproject.toml") == cur)


def case_delete_manifest(root: Path) -> None:
    t = root / "tools"
    touch_tool(root)
    git(t, "rm", "-q", f"{TOOL}/pyproject.toml")
    git(t, "add", f"{TOOL}/touch.py")
    h, before = heads(root), snap(root)
    r = commit(t)
    expect("stops (fail closed)", r.returncode != 0)
    expect("no commit, nothing written", heads(root) == h and snap(root) == before)


def case_not_checked_out(root: Path) -> None:
    git(root, "submodule", "deinit", "-q", "-f", "site")
    t = root / "tools"
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    touch_tool(root)
    git(t, "add", f"{TOOL}/touch.py")
    r = commit(t)
    out = r.stdout + r.stderr
    expect("bump planned and applied", f"tools/{TOOL}:" in out, tail(r))
    expect("commit succeeds while site is deinitialized", r.returncode == 0, tail(r))
    expect(
        "local-configs-check skips site's entries", "check_local_configs: skipped" in out, tail(r)
    )
    expect("bumped exactly once", ver(t, "HEAD", f"{TOOL}/pyproject.toml") == bump_patch(cur))


def bump_patch(v: str) -> str:
    a, b, c = v.split(".")
    return f"{a}.{b}.{int(c) + 1}"


def case_skill_fixer_other_repo(root: Path) -> None:
    s = root / "skills"
    skill = root / SKILL
    rel = SKILL.removeprefix("skills/")
    stripped = (
        "\n".join(x for x in read(skill).splitlines() if not x.strip().startswith("version:"))
        + "\n"
    )
    write(skill, stripped)
    git(s, "commit", "-q", "-am", "test: drop version", "--no-verify")
    # commit a SKILL.md change in tools
    tskill = next((root / "tools/_plugin").rglob("SKILL.md"))
    edit_skill(tskill)
    git(root / "tools", "add", str(tskill.relative_to(root / "tools")))
    before = snap(root)
    r = commit(root / "tools")
    expect("tools commit succeeds", r.returncode == 0, tail(r))
    expect("tools clean afterwards", git(root / "tools", "status", "--porcelain") == "")
    expect("skills SKILL.md not rewritten", read(s / rel) == stripped)
    unchanged(before, snap(root), "tools")


def case_submodule_skill_commit(root: Path) -> None:
    s = root / "skills"
    skill = root / SKILL
    edit_skill(skill)
    git(s, "add", SKILL.removeprefix("skills/"))
    before = snap(root)
    r = commit(s)
    catalog = "plugins/coding/skills/CATALOG.md"
    expect("commit succeeds at the first try", r.returncode == 0, tail(r))
    expect("CATALOG.md in the same commit", catalog in git(s, "show", "--name-only", "HEAD"))
    expect(
        "skills clean afterwards",
        git(s, "status", "--porcelain") == "",
        git(s, "status", "--porcelain"),
    )
    unchanged(before, snap(root), "skills")
    # pointer update in the umbrella regenerates the aggregates
    git(root, "add", "skills")
    r = commit(root)
    expect_lockable("umbrella pointer commit succeeds", r)
    left = git(root, "status", "--porcelain")
    expect("umbrella clean after the pointer commit", left == "", left)


def case_catalog_hand_edited(root: Path) -> None:
    s = root / "skills"
    edit_skill(root / SKILL)
    git(s, "add", SKILL.removeprefix("skills/"))
    catalog = s / "plugins/coding/skills/CATALOG.md"
    append(catalog, "hand edit\n")
    h, before = heads(root), snap(root)
    r = commit(s)
    expect("stops", r.returncode != 0)
    expect("message names CATALOG.md", "CATALOG.md must be regenerated" in tail(r), tail(r))
    expect("no commit, nothing written", heads(root) == h and snap(root) == before)


def case_catalog_with_parallel_generate(root: Path) -> None:
    """agent-compat: CATALOG.md is staged while the agent-tooling generate job runs."""
    a = root / "agent-compat"
    skill = next((a / "_plugin/agent-compat-tools/skills").rglob("SKILL.md"))
    edit_skill(skill)
    hooks = "hooks/agent-tooling/agent_tooling/hooks"
    source = a / hooks / "common/rules.py"  # inlined into generated/*/scoped_rules.py
    append(source, "\n# touched\n")
    git(a, "add", "-u")
    r = commit(a)
    expect("commit succeeds", r.returncode == 0, tail(r))
    files = git(a, "show", "--name-only", "HEAD")
    expect("CATALOG.md in the same commit", "agent-compat-tools/skills/CATALOG.md" in files)
    # stage_fixed re-adds only files that were already staged, so the regenerated hook
    # files stay unstaged and go into a follow-up commit (lefthook-automation.md).
    left = git(a, "status", "--porcelain").splitlines()
    expect("the generate job rewrote generated files", bool(left))
    expect(
        "nothing but generated files left",
        all(x.startswith(f" M {hooks}/generated/") for x in left),
        "\n".join(left),
    )


def _commit_tool_bump(root: Path) -> None:
    """A tool bump in tools (the umbrella lock is stale afterwards), staged as a pointer."""
    touch_tool(root)
    git(root / "tools", "add", f"{TOOL}/touch.py")
    r = commit(root / "tools")
    expect("tools commit succeeds", r.returncode == 0, tail(r))
    expect("uv.lock untouched by the tools commit", git(root, "diff", "--", "uv.lock") == "")
    git(root, "add", "tools")


def _expect_locked_pointer(root: Path) -> None:
    expect("uv.lock in the pointer commit", "uv.lock" in git(root, "show", "--name-only", "HEAD"))
    expect(
        "umbrella clean afterwards",
        git(root, "status", "--porcelain") == "",
        git(root, "status", "--porcelain"),
    )
    r = run(root, "uv", "lock", "--check", check=False)
    expect("uv lock --check passes", r.returncode == 0, tail(r))


def case_pointer_uv_lock(root: Path) -> None:
    _commit_tool_bump(root)
    r = commit(root)
    expect_lockable("pointer commit succeeds", r)
    _expect_locked_pointer(root)


def case_pointer_uv_lock_left_by_uv_run(root: Path) -> None:
    _commit_tool_bump(root)
    run(root, "uv", "lock")  # what a manual `uv run` leaves unstaged
    r = commit(root)
    expect_lockable("pointer commit succeeds", r)
    _expect_locked_pointer(root)


def case_pointer_uv_lock_paths(root: Path) -> None:
    _commit_tool_bump(root)
    h, before = heads(root), snap(root)
    r = commit(root, "--", "tools")
    expect("stops", r.returncode != 0)
    expect("message names path-limited commit", "path-limited commit" in tail(r), tail(r))
    expect("no commit, nothing written", heads(root) == h and snap(root) == before)


def case_pointer_uv_lock_partially_staged(root: Path) -> None:
    """uv.lock staged (stale) with further unstaged changes: lefthook hides the latter."""
    _commit_tool_bump(root)
    lock = root / "uv.lock"
    append(lock, "# staged\n")
    git(root, "add", "uv.lock")
    append(lock, "# unstaged\n")
    r = commit(root)
    expect_lockable("pointer commit succeeds", r)
    expect("unstaged part kept", "# unstaged" in read(lock))
    expect("unstaged part not committed", "# unstaged" not in git(root, "show", "HEAD:uv.lock"))
    git(root, "checkout", "-q", "--", "uv.lock")
    r = run(root, "uv", "lock", "--check", check=False)
    expect("the committed uv.lock is up to date", r.returncode == 0, tail(r))


def case_umbrella_pointer_dirty_submodule(root: Path) -> None:
    s = root / "skills"
    skill = root / SKILL
    edit_skill(skill)
    git(s, "commit", "-q", "-am", "test: change", "--no-verify")
    git(root, "add", "skills")
    write(s / "dirty.txt", "u\n")  # untracked in skills
    h, before = heads(root), snap(root)
    r = commit(root)
    expect("stops", r.returncode != 0)
    # lefthook fails to stash the dirty gitlink before any job (pre-existing lefthook behavior)
    expect(
        "stopped by lefthook or preflight",
        "Failed to save unstaged changes" in tail(r)
        or "skills: has uncommitted or untracked changes" in tail(r),
        tail(r),
    )
    expect("no commit, nothing written by any fix job", heads(root) == h and snap(root) == before)
    # rerun after cleaning the submodule
    (s / "dirty.txt").unlink()
    r = commit(root)
    expect_lockable("rerun after cleaning succeeds", r)


def _wrapper(root: Path, repo: Path | None = None) -> subprocess.CompletedProcess[str]:
    # -X utf8 only affects the wrapper's own output; the hooks do not inherit it.
    cmd = (sys.executable, "-X", "utf8", str(root / WRAPPER), "-m", "test: case")
    return run(repo or root, *cmd, check=False)


def case_wrapper_dirty_submodule(root: Path) -> None:
    """commit.py refuses a staged gitlink of a dirty submodule before starting git commit."""
    s = root / "skills"
    edit_skill(root / SKILL)
    git(s, "commit", "-q", "-am", "test: change", "--no-verify")
    git(root, "add", "skills")

    def refused(label: str, reason: str) -> None:
        h, before = heads(root), snap(root)
        r = _wrapper(root)
        expect(f"{label}: exits with 2", r.returncode == 2, f"rc={r.returncode} {tail(r)}")
        expect(
            f"{label}: names the submodule and the reason",
            "コミットに入るサブモジュールが汚れている" in r.stdout
            and f"- skills: {reason}" in r.stdout,
            tail(r),
        )
        expect(f"{label}: nothing written", heads(root) == h and snap(root) == before)

    write(s / "dirty.txt", "u\n")
    refused("untracked file", "未追跡のファイルがある")
    (s / "dirty.txt").unlink()
    append(s / "README.md", "\nx\n")
    refused("modified file", "未コミットの変更がある")
    git(s, "checkout", "-q", "--", "README.md")
    git(s, "commit", "-q", "--allow-empty", "-m", "test: ahead", "--no-verify")
    refused("HEAD ahead of the gitlink", "HEAD がステージした gitlink と違う")
    git(root, "add", "skills")
    r = _wrapper(root)
    expect_lockable("succeeds once the submodule is clean and staged", r)
    expect("wrapper reports the commit", "RESULT: committed" in r.stdout, tail(r))


def case_umbrella_pointer_unstaged(root: Path) -> None:
    s = root / "skills"
    skill = root / SKILL
    edit_skill(skill)
    git(s, "commit", "-q", "-am", "test: change", "--no-verify")
    reg = root / "registry/ai-tools.yaml"
    append(reg, "\n# touched\n")
    git(root, "add", "registry/ai-tools.yaml")
    h, before = heads(root), snap(root)
    r = commit(root)
    expect("stops", r.returncode != 0)
    expect(
        "message names the unstaged gitlink",
        "skills: HEAD is not the gitlink staged" in tail(r),
        tail(r),
    )
    expect("no commit, nothing written", heads(root) == h and snap(root) == before)


def case_preflight_blocks_parallel_jobs(root: Path) -> None:
    """Preflight failure stops the parallel fix jobs too (gh-aw compile / agent-tooling)."""
    s = root / "skills"
    write(s / "dirty.txt", "u\n")
    reg = root / "registry/ai-tools.yaml"
    append(reg, "\n# touched\n")
    wf = next((root / ".github/workflows").glob("*.md"), None)
    paths = ["registry/ai-tools.yaml"]
    if wf:
        append(wf, "\n")
        paths.append(str(wf.relative_to(root)))
    git(root, "add", *paths)
    h, before = heads(root), snap(root)
    r = commit(root)
    expect("stops", r.returncode != 0)
    expect("no fix job wrote anything", heads(root) == h and snap(root) == before)
    expect(
        "message names the stale submodule",
        "skills: has uncommitted or untracked changes" in tail(r),
        tail(r),
    )
    expect(
        "lefthook did not start the fix stage", "compile gh-aw" not in r.stdout + r.stderr, tail(r)
    )


def case_hook_env_temp_index(root: Path) -> None:
    """A user-set GIT_INDEX_FILE (temporary index) for a plain commit."""
    t = root / "tools"
    tmp_index = Path(git(t, "rev-parse", "--absolute-git-dir").strip()) / "tmp-index"
    env_index = dict(ENV, GIT_INDEX_FILE=str(tmp_index))
    run(t, "git", "read-tree", "HEAD", env=env_index)
    touch_tool(root)
    run(t, "git", "add", f"{TOOL}/touch.py", env=env_index)
    cur = ver(t, "HEAD", f"{TOOL}/pyproject.toml")
    r = run(t, "git", "commit", "-q", "-m", "test: tmp", check=False, env=env_index)
    print(
        f"      rc={r.returncode} HEAD version={ver(t, 'HEAD', f'{TOOL}/pyproject.toml')}"
        f" (was {cur}); real index: {git(t, 'status', '--porcelain').strip() or '(clean)'}"
    )
    tmp_index.unlink(missing_ok=True)


def case_text_links(root: Path) -> None:
    """A broken link stops the commit; a textgraph that cannot run does not."""
    repo = root / "experiments"
    write(repo / "linked.md", "[x](missing-target.md)\n")
    git(repo, "add", "linked.md")
    h = heads(root)
    r = commit(repo)
    expect("stops on a broken link", r.returncode != 0 and heads(root) == h, tail(r))
    expect("message names the link", "linked.md:1: missing-target.md" in tail(r), tail(r))
    write(root / "tools/textgraph/textgraph/check.py", "def broken(:\n")
    r = commit(repo)
    expect("a broken textgraph does not stop the commit", r.returncode == 0, tail(r))


def case_text_urls(root: Path) -> None:
    """A dead URL stops the commit; a textgraph that cannot run only warns. Uses no network."""
    repo = root / "experiments"
    origin = git(repo, "remote", "get-url", "origin").strip()
    # A GitHub URL of the repository itself is decided from its file list, without HTTP.
    git(repo, "remote", "set-url", "origin", "https://github.com/fdshg693/AI-experiments.git")
    url = "https://github.com/fdshg693/AI-experiments/blob/main/missing-target.md"
    try:
        write(repo / "plain.json", "{}\n")
        git(repo, "add", "plain.json")
        r = _wrapper(root, repo)
        ran = "check new URLs" in r.stdout
        expect("skipped without documents", r.returncode == 0 and not ran, tail(r))
        write(repo / "linked.md", f"[x]({url})\n")
        git(repo, "add", "linked.md")
        h = heads(root)
        r = _wrapper(root, repo)
        expect("stops on a dead URL", r.returncode != 0 and heads(root) == h, tail(r))
        expect("message names the URL", f"linked.md:1: {url}" in r.stdout, tail(r))
        expect("the fix is explained", "ignore_urls" in r.stdout, tail(r))
        write(root / "tools/textgraph/textgraph/urls.py", "def broken(:\n")
        r = _wrapper(root, repo)
        expect("a broken textgraph does not stop the commit", r.returncode == 0, tail(r))
        expect("the wrapper shows the warning", "URLs were not checked" in r.stdout, tail(r))
        git(root / "tools", "checkout", "-q", "--", "textgraph")
        umbrella_url = "https://github.com/fdshg693/AI/blob/main/missing-target.md"
        umbrella_origin = git(root, "remote", "get-url", "origin").strip()
        git(root, "remote", "set-url", "origin", "https://github.com/fdshg693/AI.git")
        try:
            write(root / "docs/linked.md", f"[x]({umbrella_url})\n")
            git(root, "add", "docs/linked.md")
            r = commit(root)
            expect("stops in the umbrella too", r.returncode != 0, tail(r))
            expect("message names it", "docs/linked.md:1: https" in r.stderr + r.stdout, tail(r))
        finally:
            git(root, "remote", "set-url", "origin", umbrella_origin)
    finally:
        git(repo, "remote", "set-url", "origin", origin)


CASES = {k.removeprefix("case_"): v for k, v in dict(globals()).items() if k.startswith("case_")}
CURRENT = ""


def main() -> int:
    global CURRENT
    if isinstance(sys.stdout, io.TextIOWrapper):  # a redirected stdout is cp932 on Windows
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__, "Cases:", *CASES, sep="\n  ")
        return 0 if args else 2
    work = Path(args.pop(0))
    if not work.is_absolute() or work.resolve().is_relative_to(AI):
        sys.exit("workdir must be absolute and outside the repository")
    want_setup = "--setup" in args
    args = [a for a in args if a != "--setup"]
    if unknown := [a for a in args if a not in CASES]:
        sys.exit(f"unknown case: {', '.join(unknown)}")
    work.mkdir(parents=True, exist_ok=True)
    root = work / "real"
    if want_setup or not root.exists():
        print("setup ...", flush=True)
        setup(root)
    for name in args or list(CASES):
        CURRENT = name
        reset(root)
        print(f"== {name}", flush=True)
        try:
            CASES[name](root)
        except Exception as e:  # noqa: BLE001
            expect("case raised", False, repr(e))
    reset(root)
    print("\nFAILURES:" if FAILURES else "\nall ok", *FAILURES, sep="\n  ")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
