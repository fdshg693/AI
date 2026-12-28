#!/usr/bin/env python3
"""Lint plan folders: frontmatter, step states, dependencies, and required sections.

Usage:
    uv run plans/lint_plans.py                # the folder this script is in
    uv run plans/lint_plans.py plans
    python plans/lint_plans.py plans [--strict]
    uv run plans/lint_plans.py plans --only plans/foo/01-api.md plans/bar.md
    uv run plans/lint_plans.py --examples plans/references

Checks (plan = `{plan-name}/00-overview.md` or a single-file plan `{plan-name}.md`;
last step = `99-wrap-up`, or `wrap-up` in a single-file plan). (W) = warning only.

Frontmatter
    - it exists; `type` is Plan / Plan Step; a plan's `status` is one of the 6 values
    - old format: a step file has `status`, or `## 実装ステータス` remains
    - `order` is `N/M` with 1 <= N <= M; required when depends_on/blocks exist
    - depends_on / blocks: target exists, no self reference, mutual pairing, no cycles
    - rough/ files: type Rough Plan, status in the 4 rough values
`steps:` (while `status` is planning-*, only the values and duplicate keys are checked)
    - exists; values are todo / in-progress / paused / done; no duplicate keys
    - keys and step files match one to one (folder plans); the last key is the last step
    - agrees with `status` (expected_status)
    - the last step stays `todo` until every other step is `done`
Sections (skipped while `status` is planning-*)
    - required `##` sections per file kind (REQUIRED_SECTIONS; the source of truth is the
      "節構成" table in guides/plan-writing.md -- keep both in sync)
    - 作業単位: no unchecked item when `done`, no checked item when `todo`, at least one item
      when `in-progress` / `paused`; more than 5 items in an unfinished step (W)
    - 中断メモ: exists with its 4 fields filled if and only if the step is `paused`
      (not needed for the last step)
    - 報告事項: checked items have a destination after `→`; relative links there resolve
    - 報告事項 / 完了記録: no unchecked item and not empty once the last step is `paused` / `done`
    - 組み替えの記録: each item starts with a date and contains a commit hash
Git and leftovers
    - the plan file of an implementing-* plan is tracked by git (staged is enough)
    - every other step is done but the last one is not (report or answer pending) (W)
    - an implementing-done plan without `thread:` still exists; lists links to it (W)
    - progress/ headings that belong in 99-wrap-up.md (W)
    - snapshot/ remains (W)
    - with --only: a plan was deleted before its last step was `paused` / `done` in HEAD (W)

Problems are printed as `path:line: message`.
Exit code 1 if any error. `--strict` also fails on warnings.

`--only PATH...` reports only the problems of the plans the paths belong to (every plan is
still read, so dependency checks do not change). For a path that no longer exists, plans whose
depends_on / blocks point at it are reported too. Paths that are not part of a plan are ignored.

`--examples` lints the template samples (`references/`, laid out like `plans/`):
references to (fictional) sibling plans that do not exist are only warnings, and the git
and "still exists" / "report pending" checks are skipped.

Only the standard library is used.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

PLAN_STATUSES = {
    "planning-research",
    "planning-breakdown",
    "ready",
    "implementing-started",
    "implementing-in-progress",
    "implementing-done",
}
STEP_STATES = ("todo", "in-progress", "paused", "done")
# Where a step's `status` of the old format goes; anything else is `todo`.
OLD_STEP_STATES = {
    "implementing-started": "in-progress",
    "implementing-in-progress": "in-progress",
    "implementing-done": "done",
}
ROUGH_STATUSES = {"drafting", "ready-for-plan", "promoted", "abandoned"}
SKIP_DIRS = {"guides", "references", "snapshot", "progress", "rough"}
OVERVIEW = "00-overview.md"
FOLDER_LAST_STEP = "99-wrap-up"
SINGLE_LAST_STEP = "wrap-up"
UNITS_SECTION = "作業単位"
MEMO_SECTION = "中断メモ"
REPORT_SECTION = "報告事項"
COMPLETION_SECTION = "完了記録"
REPLAN_SECTION = "組み替えの記録"
OLD_STATUS_SECTION = "実装ステータス"
# Required `##` headings, matched by prefix. Source of truth: guides/plan-writing.md「節構成」.
# 作業単位 is not required for `done` steps.
REQUIRED_SECTIONS = {
    "overview": (
        "要件",
        "実装ステップ",
        "主要な決定事項",
        "変更/新規ファイル一覧",
        "ルール更新ポイント",
        "進め方",
    ),
    "implementation": (
        "やること",
        "読むべきファイル",
        "触るファイル",
        "決定事項",
        "ルール更新ポイント",
        UNITS_SECTION,
        "進め方",
    ),
    "research": ("やること", "調査観点", "調査結果", UNITS_SECTION, "進め方"),
    "wrap-up": (REPORT_SECTION, COMPLETION_SECTION),
    "single": (
        "やること",
        "読むべきファイル",
        "触るファイル",
        "決定事項",
        "ルール更新ポイント",
        "進め方",
        REPORT_SECTION,
        COMPLETION_SECTION,
    ),
}
RESEARCH_MARKER = "調査観点"
MAX_UNITS = 5
MEMO_FIELDS = ("済んだこと", "残り", "次にやること", "再開条件")
MISPLACED_IN_PROGRESS = ("気づ", "課題", "残", "後続", "未対応", "TODO", COMPLETION_SECTION)
SKIP_FILES = {"readme.md", "agents.md", "claude.md"}
# A git hook sets these for the repository being committed, which may not own the plans.
GIT_LOCATION_VARS = {
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_PREFIX",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
}

FRONTMATTER = re.compile(r"^---\r?\n(.*?)\r?\n---", re.DOTALL)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
CHECKBOX = re.compile(r"^\s*[-*+] \[([ xX])\]\s*(.*)$")
LIST_ITEM = re.compile(r"^[-*+]\s+(.*)$")
MEMO_FIELD = re.compile(rf"^\s*[-*+]\s+\**({'|'.join(MEMO_FIELDS)})\**\s*[:：]\**\s*(.*)$")
LINK_TARGET = re.compile(r"\]\(<?([^)#\s>]+)")
CODE_SPAN = re.compile(r"`[^`]*`")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}(?!\d)")
COMMIT_HASH = re.compile(r"(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])")


class Frontmatter(dict):
    """Frontmatter values plus the file line number of each key / list item / nested key."""

    def __init__(self):
        super().__init__()
        self.lines = {}
        self.duplicates = []  # [(parent key, nested key, line number)]

    def line(self, key):
        return self.lines.get(key, 1)

    def text(self, key):
        """The scalar value, or "" when the key is missing or not a scalar."""
        value = self.get(key)
        return value if isinstance(value, str) else ""

    @property
    def steps(self):
        value = self.get("steps")
        return value if isinstance(value, dict) else {}


def parse_frontmatter(text):
    """Minimal parser: scalars, and `key:` followed by `- item` lists or one level of
    `nested-key: value`. Comments stripped."""
    match = FRONTMATTER.match(text)
    if not match:
        return None
    fm, current = Frontmatter(), None
    for lineno, raw in enumerate(match.group(1).splitlines(), start=2):
        line = re.sub(r"(^|\s+)#.*$", "", raw).rstrip()
        if not line.strip():
            continue
        item = re.match(r"^\s+-\s+(.+)$", line)
        if item and current is not None:
            if not isinstance(fm.get(current), list):
                fm[current] = []
            fm.lines[f"{current}[{len(fm[current])}]"] = lineno
            fm[current].append(item.group(1).strip())
            continue
        nested = re.match(r"^\s+([^\s:][^:]*?)\s*:(?:\s+(.*))?$", line)
        if nested and current is not None and (fm[current] == [] or isinstance(fm[current], dict)):
            if not isinstance(fm[current], dict):
                fm[current] = {}
            key = nested.group(1).strip("'\"")
            if key in fm[current]:
                fm.duplicates.append((current, key, lineno))
                continue
            fm[current][key] = (nested.group(2) or "").strip().strip("'\"")
            fm.lines[f"{current}.{key}"] = lineno
            continue
        kv = re.match(r"^([\w-]+):\s*(.*)$", line)
        if kv:
            current = kv.group(1)
            fm[current] = kv.group(2).strip() if kv.group(2).strip() else []
            fm.lines[current] = lineno
    return fm


def as_list(value):
    if isinstance(value, list):
        return value
    return [value] if value and isinstance(value, str) else []


def expected_status(states):
    """The plan `status` that matches the step states."""
    if all(state == "todo" for state in states):
        return "ready"
    if all(state == "done" for state in states):
        return "implementing-done"
    return "implementing-in-progress" if "done" in states else "implementing-started"


def relative_links(text):
    """Relative link targets in Markdown text, without anchors."""
    for link in LINK_TARGET.finditer(CODE_SPAN.sub("", text)):
        if not URL_SCHEME.match(link.group(1)):
            yield unquote(link.group(1))


def run_git(folder, *args):
    """stdout of git run in `folder`, or None when git or the repository is unavailable."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_LOCATION_VARS}
    try:
        result = subprocess.run(
            ["git", "--literal-pathspecs", "-C", str(folder), *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


class Section:
    """Lines below one `##` heading: [(line number, text, inside a code block)]."""

    def __init__(self, line):
        self.line = line
        self.lines = []

    def is_empty(self):
        return not COMMENT.sub("", "\n".join(text for _, text, _ in self.lines)).strip()

    def items(self, pattern):
        """[(line number, match, item text)] of list items outside code blocks.

        The item text includes its indented continuation lines."""
        found = []
        for lineno, text, fenced in self.lines:
            match = None if fenced else pattern.match(text)
            if match:
                found.append((lineno, match, [match.group(match.lastindex)]))
            elif found and not fenced and text[:1].isspace() and text.strip():
                found[-1][2].append(text.strip())
        return [(lineno, match, "\n".join(texts)) for lineno, match, texts in found]

    def checkboxes(self):
        """[(line number, checked, text)]"""
        return [(n, m.group(1) != " ", text) for n, m, text in self.items(CHECKBOX)]


class Document:
    """A Markdown file split into headings and `##` sections, ignoring code blocks."""

    def __init__(self, path):
        text = path.read_text(encoding="utf-8")
        self.frontmatter = parse_frontmatter(text)
        front = FRONTMATTER.match(text)
        skip = len(front.group(0).splitlines()) if front else 0
        self.lines = []  # [(line number, text, fenced)] without the frontmatter
        self.headings = []  # [(line number, level, title)]
        self._sections = []  # [(title, Section)]
        fence, section = None, None
        for lineno, line in enumerate(text.splitlines(), start=1):
            if lineno <= skip:
                continue
            mark, fenced = FENCE.match(line), fence is not None
            if fence is None and mark:
                fence, fenced = mark.group(1), True
            elif mark and mark.group(1).startswith(fence) and not mark.group(2).strip():
                fence = None
            self.lines.append((lineno, line, fenced))
            heading = None if fenced else HEADING.match(line)
            if heading:
                level, title = len(heading.group(1)), heading.group(2)
                self.headings.append((lineno, level, title))
                if level <= 2:
                    section = Section(lineno) if level == 2 else None
                    if section:
                        self._sections.append((title, section))
                    continue
            if section:
                section.lines.append((lineno, line, fenced))

    def section(self, name):
        """The first `##` section whose title starts with `name`, or None."""
        return next((s for title, s in self._sections if title.startswith(name)), None)


class Linter:
    def __init__(self, root, examples=False):
        self.root = root
        self.resolved_root = root.resolve()
        self.examples = examples
        self.only = None  # plans to report (names directly under root); None = all
        self._errors = []  # [(owners, message)]
        self._warnings = []
        self.plans = {}  # {resolved plan file: frontmatter}

    def owner(self, path):
        """The name directly under root (`foo` or `foo.md`) that `path` belongs to."""
        plain = Path(os.path.normpath(path))  # `..` would hide which plan it is
        for base, target in ((self.root, plain), (self.resolved_root, path.resolve())):
            if target != base and target.is_relative_to(base):
                return target.relative_to(base).parts[0]
        return None

    def shown(self, path):
        """`path` as seen from the root given on the command line."""
        if path.is_relative_to(self.resolved_root):
            return self.root / path.relative_to(self.resolved_root)
        return path

    def _add(self, problems, path, msg, line, also):
        shown = self.shown(path)
        text = f"{shown}:{line}: {msg}" if line else f"{shown}: {msg}"
        problems.append(({self.owner(p) for p in (path, *also)}, text))

    def error(self, path, msg, line=None, also=()):
        self._add(self._errors, path, msg, line, also)

    def warn(self, path, msg, line=None, also=()):
        self._add(self._warnings, path, msg, line, also)

    def _reported(self, problems):
        return [text for owners, text in problems if self.only is None or owners & self.only]

    @property
    def errors(self):
        return self._reported(self._errors)

    @property
    def warnings(self):
        return self._reported(self._warnings)

    # frontmatter

    def load(self, path):
        doc = Document(path)
        if doc.frontmatter is None:
            self.error(path, "frontmatter が無い", 1)
            return None
        return doc

    def lint_type(self, path, fm, expected):
        if fm.get("type") != expected:
            self.error(
                path,
                f"type は '{expected}' であるべき（現在: {fm.get('type')!r}）",
                fm.line("type"),
            )

    def lint_plan_frontmatter(self, path, doc):
        fm = doc.frontmatter
        self.lint_type(path, fm, "Plan")
        if fm.text("status") not in PLAN_STATUSES:
            self.error(path, f"status が不正: {fm.get('status')!r}", fm.line("status"))
        old = doc.section(OLD_STATUS_SECTION)
        if old:
            self.error(
                path,
                f"`## {OLD_STATUS_SECTION}` は廃止した。状態を frontmatter の `steps:` に移して節を消す",
                old.line,
            )

    def lint_step_frontmatter(self, path, fm):
        self.lint_type(path, fm, "Plan Step")
        if "status" in fm:
            state = OLD_STEP_STATES.get(fm.text("status"), "todo")
            self.error(
                path,
                f"Plan Step に `status` は書かない。{OVERVIEW} の `steps:` に"
                f" `{path.stem}: {state}` として移す",
                fm.line("status"),
            )
        for key in ("steps", "order", "depends_on", "blocks"):
            if key in fm:
                self.error(path, f"Plan Step に `{key}` は書かない（概要のみ）", fm.line(key))

    def lint_rough(self, path):
        doc = self.load(path)
        if doc is None:
            return
        fm = doc.frontmatter
        self.lint_type(path, fm, "Rough Plan")
        if fm.text("status") not in ROUGH_STATUSES:
            self.error(path, f"rough の status が不正: {fm.get('status')!r}", fm.line("status"))

    def lint_steps(self, path, fm, last, step_names=None):
        """Check `steps:`. `step_names`: step file stems of a folder plan."""
        steps, status = fm.steps, fm.text("status")
        for parent, key, line in fm.duplicates:
            if parent == "steps":
                self.error(path, f"steps のキーが重複: {key}", line)
        invalid = [key for key, state in steps.items() if state not in STEP_STATES]
        for key in invalid:
            self.error(
                path,
                f"steps の値が不正: {key}: {steps[key]!r}（{' / '.join(STEP_STATES)} のどれか）",
                fm.line(f"steps.{key}"),
            )
        if status.startswith("planning-"):
            return
        if not steps:
            self.error(
                path,
                "`steps:` が無い。全ステップの状態を `ステップ名: todo` の形で実行順に書く"
                f"（最後は `{last}`）",
                fm.line("steps"),
            )
            return
        if step_names is not None:
            for key in steps:
                if key not in step_names:
                    self.error(
                        path, f"steps の {key} に対応する {key}.md が無い", fm.line(f"steps.{key}")
                    )
            for name in step_names:
                if name not in steps:
                    self.error(path, f"{name}.md が steps に無い", fm.line("steps"))
        final = list(steps)[-1]
        if final != last:
            self.error(path, f"steps の最後は `{last}`（現在: {final}）", fm.line(f"steps.{final}"))
        if invalid:
            return
        expected = expected_status(list(steps.values()))
        if status in PLAN_STATUSES and status != expected:
            self.error(
                path,
                f"status ({status}) が steps と合わない。steps からは {expected}",
                fm.line("status"),
            )
        others = [state for key, state in steps.items() if key != last]
        if last not in steps:
            return
        state, line = steps[last], fm.line(f"steps.{last}")
        if any(other != "done" for other in others):
            if state != "todo":
                self.error(
                    path,
                    f"ほかに done でないステップがあるのに {last} が {state}（todo に戻す）",
                    line,
                )
        elif others and state != "done" and not self.examples:
            self.warn(
                path,
                "報告済みで、削除してよいかの返事待ち"
                if state == "paused"
                else "ほかのステップは終わったが、ユーザーへの報告が残っている",
                line,
            )

    # sections

    def lint_required(self, path, doc, kind, state=None):
        for name in REQUIRED_SECTIONS[kind]:
            # An unknown state means `steps:` is broken, which is already reported.
            if name == UNITS_SECTION and state in (None, "done"):
                continue
            if doc.section(name) is None:
                self.error(path, f"必須の節 `## {name}` が無い（guides/plan-writing.md「節構成」）")

    def lint_units(self, path, doc, state):
        section = doc.section(UNITS_SECTION)
        if section is None or state not in STEP_STATES:
            return
        boxes = section.checkboxes()
        for lineno, checked, _ in boxes:
            if state == "done" and not checked:
                self.error(path, "ステップは done だが、作業単位に未チェックがある", lineno)
            elif state == "todo" and checked:
                self.error(path, "ステップは todo だが、作業単位にチェックがある", lineno)
        if state in ("in-progress", "paused") and not boxes:
            self.error(path, f"ステップは {state} だが、作業単位の項目が無い", section.line)
        if state != "done" and len(boxes) > MAX_UNITS:
            self.warn(
                path,
                f"作業単位が {len(boxes)} 項目ある（{MAX_UNITS} を超えたらステップの分割を考える）",
                section.line,
            )

    def lint_memo(self, path, doc, required, allowed):
        section = doc.section(MEMO_SECTION)
        if section is None:
            if required:
                self.error(path, f"paused だが `## {MEMO_SECTION}` が無い")
            return
        if not allowed:
            self.error(
                path,
                f"paused でないのに `## {MEMO_SECTION}` がある（本文に取り込んで節を消す）",
                section.line,
            )
            return
        fields, current = {}, None
        for _, text, _ in section.lines:
            field = MEMO_FIELD.match(text)
            if field:
                current, text = field.group(1), field.group(2)
                fields.setdefault(current, "")
            if current:
                fields[current] += text.strip()
        for name in MEMO_FIELDS:
            if not fields.get(name):
                self.error(
                    path,
                    f"{MEMO_SECTION}の「{name}」が{'空' if name in fields else '無い'}",
                    section.line,
                )

    def lint_wrap_up(self, path, doc, state):
        report = doc.section(REPORT_SECTION)
        closing = state in ("paused", "done")
        for lineno, checked, text in report.checkboxes() if report else ():
            _, _, destination = text.partition("→")
            if checked and not destination.strip():
                self.error(path, f"{REPORT_SECTION}のチェック済み項目に `→ 行き先` が無い", lineno)
            if closing and not checked:
                self.error(
                    path,
                    f"最後のステップが {state} だが、{REPORT_SECTION}に未チェックがある",
                    lineno,
                )
            for link in relative_links(destination):
                if not (path.parent.resolve() / link).exists():
                    add = self.warn if self.examples else self.error
                    add(path, f"{REPORT_SECTION}の行き先のリンクが切れている: {link}", lineno)
        for name in (REPORT_SECTION, COMPLETION_SECTION):
            section = doc.section(name)
            if closing and section and section.is_empty():
                self.error(path, f"最後のステップが {state} だが `## {name}` が空", section.line)

    def lint_replans(self, path, doc):
        section = doc.section(REPLAN_SECTION)
        for lineno, _, text in section.items(LIST_ITEM) if section else ():
            if not DATE.match(text):
                self.error(path, f"{REPLAN_SECTION}の項目が日付（YYYY-MM-DD）で始まらない", lineno)
            if not COMMIT_HASH.search(text):
                self.error(path, f"{REPLAN_SECTION}の項目に組み替え前の hash が無い", lineno)

    # plans

    def lint_tracked(self, path, fm):
        if self.examples or not fm.text("status").startswith("implementing-"):
            return
        real = path.resolve()  # plans/ may be a junction into another repository
        if run_git(real.parent, "ls-files", "--", real.name) == "":
            self.error(
                path,
                "実行に着手しているが git に追跡されていない（着手前に初版をコミットする）",
                fm.line("status"),
            )

    @staticmethod
    def step_files(folder):
        return [p for p in sorted(folder.glob("[0-9][0-9]-*.md")) if not p.name.startswith("00-")]

    def lint_step(self, path, fm):
        """`fm`: the overview frontmatter, or None when it could not be read."""
        doc = self.load(path)
        if doc is None:
            return
        self.lint_step_frontmatter(path, doc.frontmatter)
        if fm is None or fm.text("status").startswith("planning-"):
            return
        state = fm.steps.get(path.stem)
        if path.stem == FOLDER_LAST_STEP:
            self.lint_required(path, doc, "wrap-up")
            self.lint_wrap_up(path, doc, state)
            return
        research = doc.section(RESEARCH_MARKER) is not None
        self.lint_required(path, doc, "research" if research else "implementation", state)
        self.lint_units(path, doc, state)
        if state in STEP_STATES:
            self.lint_memo(path, doc, required=state == "paused", allowed=state == "paused")

    def lint_folder_plan(self, folder, overview):
        doc = self.load(overview)
        fm = doc.frontmatter if doc else None
        steps = self.step_files(folder)
        if doc:
            self.lint_plan_frontmatter(overview, doc)
            self.lint_steps(overview, fm, FOLDER_LAST_STEP, [p.stem for p in steps])
            if not fm.text("status").startswith("planning-"):
                self.lint_required(overview, doc, "overview")
                self.lint_replans(overview, doc)
            self.lint_tracked(overview, fm)
        for step in steps:
            self.lint_step(step, fm)
        for rough in sorted(folder.glob("rough/*.md")):
            self.lint_rough(rough)
        for progress in sorted(folder.glob("progress/*.md")):
            for lineno, _, title in Document(progress).headings:
                if title.startswith(MISPLACED_IN_PROGRESS):
                    self.warn(
                        progress,
                        f"「{title}」は progress ではなく {FOLDER_LAST_STEP}.md に書く",
                        lineno,
                    )
        if (folder / "snapshot").is_dir():
            self.warn(folder / "snapshot", "snapshot/ は廃止した。コミット済みなら消してよい")
        return fm

    def lint_single_plan(self, path):
        doc = self.load(path)
        if doc is None:
            return None
        fm = doc.frontmatter
        self.lint_plan_frontmatter(path, doc)
        self.lint_steps(path, fm, SINGLE_LAST_STEP)
        if not fm.text("status").startswith("planning-"):
            self.lint_required(path, doc, "single")
            paused = [key for key, state in fm.steps.items() if state == "paused"]
            if fm.steps:
                self.lint_memo(
                    path,
                    doc,
                    required=any(key != SINGLE_LAST_STEP for key in paused),
                    allowed=bool(paused),
                )
            self.lint_wrap_up(path, doc, fm.steps.get(SINGLE_LAST_STEP))
            self.lint_replans(path, doc)
        self.lint_tracked(path, fm)
        return fm

    def lint_dependencies(self, plans):
        """plans: {resolved plan file path: frontmatter}"""
        graph = {}
        for path, fm in plans.items():
            deps = as_list(fm.get("depends_on"))
            blocks = as_list(fm.get("blocks"))
            order = fm.text("order")
            if (deps or blocks) and not re.match(r"^\d+/\d+$", order):
                self.error(
                    path,
                    "依存関係があるプランには `order: N/M` が必須",
                    fm.line("order") if order else 1,
                )
            elif order:
                if not re.match(r"^\d+/\d+$", order):
                    self.error(path, f"order の書式が不正: {order}", fm.line("order"))
                else:
                    cur, total = map(int, order.split("/"))
                    if not 1 <= cur <= total:
                        self.error(path, f"order が範囲外: {order}", fm.line("order"))
            for key, items in (("depends_on", deps), ("blocks", blocks)):
                back_key = "blocks" if key == "depends_on" else "depends_on"
                for i, item in enumerate(items):
                    line = fm.line(f"{key}[{i}]")
                    target = (path.parent / item).resolve()
                    if target == path:
                        self.error(path, f"{key} が自己参照", line)
                    elif target not in plans:
                        report = self.warn if self.examples and not target.exists() else self.error
                        report(path, f"{key} の参照先が見つからない/lint対象外: {item}", line)
                    else:
                        back = [
                            (target.parent / b).resolve()
                            for b in as_list(plans[target].get(back_key))
                        ]
                        if path not in back:
                            self.error(
                                path,
                                f"{key} {item} に対応する {back_key} が相手側に無い（片側宣言）",
                                line,
                            )
            graph[path] = {(path.parent / d).resolve() for d in deps}

        visiting, done = set(), set()

        def visit(node, trail):
            if node in done:
                return
            if node in visiting:
                cycle = trail[trail.index(node) :] + [node]
                names = " -> ".join(self.owner(p) for p in cycle)
                self.error(
                    node, f"depends_on が循環: {names}", plans[node].line("depends_on"), also=cycle
                )
                return
            visiting.add(node)
            for nxt in graph.get(node, ()):
                if nxt in graph:
                    visit(nxt, trail + [node])
            visiting.discard(node)
            done.add(node)

        for node in graph:
            visit(node, [])

    def references_to(self, target):
        """`path:line` of links and depends_on / blocks in other plans that point at a plan."""
        target_owner, found = self.owner(target), []
        for plan, fm in self.plans.items():
            if self.owner(plan) == target_owner:
                continue
            for key in ("depends_on", "blocks"):
                for i, item in enumerate(as_list(fm.get(key))):
                    if self.owner(plan.parent / item) == target_owner:
                        found.append((plan, fm.line(f"{key}[{i}]")))
            files = sorted(plan.parent.rglob("*.md")) if plan.name == OVERVIEW else [plan]
            for path in files:
                if "snapshot" in path.relative_to(self.resolved_root).parts:
                    continue
                for lineno, text, fenced in Document(path).lines:
                    if not fenced and any(
                        self.owner(path.parent / link) == target_owner
                        for link in relative_links(text)
                    ):
                        found.append((path, lineno))
        return [f"{self.shown(p)}:{line}" for p, line in found]

    def lint_leftovers(self):
        if self.examples:
            return
        for path, fm in self.plans.items():
            if fm.text("status") != "implementing-done" or fm.get("thread"):
                continue
            message = "完了したプランが残っている（報告し、了承を得て削除する）"
            references = self.references_to(path)
            if references:
                message += "。ほかのプランからの参照: " + ", ".join(references)
            self.warn(path, message, fm.line("status"))

    # --only

    def plan_file(self, path):
        """The plan file that the resolved `path` belongs to, or None if it is not in a plan."""
        if path == self.resolved_root or not path.is_relative_to(self.resolved_root):
            return None
        parts = path.relative_to(self.resolved_root).parts
        if len(parts) > 1:
            return None if parts[0] in SKIP_DIRS else self.resolved_root / parts[0] / OVERVIEW
        if path.is_dir():
            return None if parts[0] in SKIP_DIRS else path / OVERVIEW
        if path.suffix == ".md" and path.name.lower() not in SKIP_FILES:
            return path
        # A deleted plan folder given as such has no suffix.
        if not path.suffix and not path.exists() and parts[0] not in SKIP_DIRS:
            return path / OVERVIEW
        return None

    def select(self, paths):
        """Limit the reported problems to the plans `paths` belong to. Call after run()."""
        self.only, gone = set(), set()
        for path in (p.resolve() for p in paths):
            plan = self.plan_file(path)
            if plan is None:
                continue
            self.only.add(self.owner(plan))
            gone.update(p for p in (path, plan) if not p.exists())
        for plan, fm in self.plans.items():
            targets = as_list(fm.get("depends_on")) + as_list(fm.get("blocks"))
            if any((plan.parent / target).resolve() in gone for target in targets):
                self.only.add(self.owner(plan))
        for plan in sorted(gone):
            if plan == self.plan_file(plan):
                self.lint_deleted(plan)

    def lint_deleted(self, plan):
        if self.examples:
            return
        folder = plan.name == OVERVIEW and plan.parent != self.resolved_root
        if not folder and (plan.with_suffix("") / OVERVIEW).is_file():
            return  # converted to a folder plan
        relative = plan.relative_to(self.resolved_root)
        text = run_git(self.resolved_root, "show", f"HEAD:./{relative.as_posix()}")
        fm = parse_frontmatter(text) if text else None
        if fm is None:
            return
        last = FOLDER_LAST_STEP if folder else SINGLE_LAST_STEP
        if fm.steps.get(last) not in ("paused", "done"):
            self.warn(
                plan,
                "報告が済んでいないプランが消えている"
                "（ユーザーに報告して了承を得たか確認する。移動しただけなら問題ない）",
            )

    def run(self):
        for entry in sorted(self.root.iterdir()):
            if entry.is_dir():
                path = entry / OVERVIEW
                if entry.name in SKIP_DIRS or not path.is_file():
                    continue
                fm = self.lint_folder_plan(entry, path)
            elif entry.suffix == ".md" and entry.name.lower() not in SKIP_FILES:
                path = entry
                fm = self.lint_single_plan(entry)
            else:
                continue
            if fm is not None:
                self.plans[path.resolve()] = fm
        self.lint_dependencies(self.plans)
        self.lint_leftovers()
        return len(self.plans)


def default_plans_dir():
    """The folder of this script, relative to the working directory when it is inside it."""
    folder = Path(__file__).absolute().parent
    try:
        return folder.relative_to(Path.cwd())
    except ValueError:
        return folder


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "plans_dir",
        nargs="?",
        type=Path,
        help="プランを置くルート（例: plans）。省略時はこのスクリプトのあるフォルダ",
    )
    parser.add_argument("--strict", action="store_true", help="警告でも失敗扱いにする")
    parser.add_argument(
        "--examples", action="store_true", help="テンプレートのサンプル（references/）を検査する"
    )
    parser.add_argument(
        "--only",
        nargs="*",
        type=Path,
        metavar="PATH",
        help="指定したファイルが属するプランの問題だけを出す（消えたファイルも渡せる）",
    )
    args = parser.parse_args(argv)
    if args.plans_dir is None:
        if args.examples:
            parser.error("--examples にはサンプルのフォルダを指定する（例: plans/references）")
        args.plans_dir = default_plans_dir()
    if not args.plans_dir.is_dir():
        print(f"error: not a directory: {args.plans_dir}", file=sys.stderr)
        return 1
    linter = Linter(args.plans_dir, examples=args.examples)
    count = linter.run()
    if args.only is not None:
        linter.select(args.only)
    errors, warnings = linter.errors, linter.warnings
    for line in warnings:
        print(f"warn : {line}")
    for line in errors:
        print(f"error: {line}")
    print(f"checked {count} plan(s): {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
