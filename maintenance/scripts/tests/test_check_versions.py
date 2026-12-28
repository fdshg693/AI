from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import check_versions as cv  # noqa: E402
from check.check_versions import Banned, Config, ExceptionEntry, Truth  # noqa: E402

TODAY = dt.date(2026, 12, 22)
API = "site/api/staticwebapp.config.json"
CONFIG = Config(
    banned=(
        Banned("node", (20,), "end of life"),
        Banned("python", (3, 10), "end of life"),
        Banned("terraform", (1, 15), "end of life"),
    ),
    exceptions=(ExceptionEntry("node", (22,), (API,), dt.date(2027, 1, 31)),),
)
NO_EXCEPTIONS = Config(banned=CONFIG.banned, exceptions=())
TRUTH = Truth(
    versions={
        "node": (26, 15, 0),
        "terraform": (1, 17, 3),
        "python": (3, 13, 9),
        "pnpm": (12, 29, 0),
    },
    uv_range=">=0.13.15,<0.14",
)


def check(files: dict[str, str], config: Config = NO_EXCEPTIONS, today: dt.date = TODAY):
    declarations, problems = cv.collect(files, files.get)
    report = cv.check(config, TRUTH, declarations, today)
    report.warnings[:0] = problems
    return report


def found(path: str, text: str) -> list[tuple[int, str, cv.Version | None, bool]]:
    declarations, problems = cv.collect([path], {path: text}.get)
    assert problems == []
    return [(d.line, d.tool, d.version, d.floor) for d in declarations]


# --- Readers ---


def test_reads_mise_and_python_version() -> None:
    text = (
        '[tools]\nnode = "26.15.0"\nuv = { version = "0.13.15" }\nterraform = "latest"\njq = "1"\n'
    )
    assert found("mise.toml", text) == [
        (2, "node", (26, 15, 0), False),
        (3, "uv", (0, 13, 15), False),
        (4, "terraform", None, False),
    ]
    assert found("a/.python-version", "3.13.9\n") == [(1, "python", (3, 13, 9), False)]


def test_reads_package_json_and_pyproject() -> None:
    package = '{\n "packageManager": "pnpm@12.29.0",\n "engines": {\n  "node": ">=22"\n }\n}\n'
    assert found("a/package.json", package) == [
        (2, "pnpm", (12, 29, 0), False),
        (4, "node", (22,), True),
    ]
    project = '[project]\nname = "x"\nrequires-python = ">=3.11"\n'
    assert found("a/pyproject.toml", project) == [(3, "python", (3, 11), True)]


def test_reads_inline_script_metadata_only_from_the_block() -> None:
    script = '#!/usr/bin/env python\n# /// script\n# requires-python = ">=3.9"\n#\n# dependencies = []\n# ///\n'
    assert found("a/x.py", script) == [(3, "python", (3, 9), True)]
    assert found("a/x.py", '# requires-python = ">=3.9"\n') == []


def test_reads_dockerfile() -> None:
    text = """\
ARG NODE=22
# FROM node:18
FROM --platform=linux/amd64 node:${NODE}-slim AS node
FROM node AS build
COPY --from=node /a /a
COPY --from=ghcr.io/astral-sh/uv:0.13-python3.12-slim /uv /uv
RUN curl https://deb.nodesource.com/setup_26.x | bash - && npm i -g pnpm@12.29.0
RUN curl https://astral.sh/uv/0.13.15/install.sh | sh
RUN curl https://astral.sh/uv/install.sh | sh
FROM docker.io/library/python@sha256:abc
FROM mcr.microsoft.com/devcontainers/base:2.0.4
"""
    assert found("a/Dockerfile", text) == [
        (3, "node", (22,), False),
        (6, "uv", (0, 13), False),
        (6, "python", (3, 12), False),
        (7, "node", (26,), False),
        (7, "pnpm", (12, 29, 0), False),
        (8, "uv", (0, 13, 15), False),
        (9, "uv", None, False),
        (10, "python", None, False),
    ]


def test_reads_cloud_runtimes_but_not_required_version() -> None:
    assert found(API, '{"platform": {\n"apiRuntime": "node:22"}}') == [(2, "node", (22,), False)]
    terraform = 'required_version = ">= 1.10.0"\nruntime = "nodejs24.x"\n  runtime = "python3.14"\n'
    assert found("a/main.tf", terraform) == [
        (2, "node", (24,), False),
        (3, "python", (3, 14), False),
    ]


def test_reads_workflow_inputs_env_and_matrix() -> None:
    text = """\
on: push
env:
  NODE_VERSION: '26'
jobs:
  a:
    container: node:20
    strategy:
      matrix:
        py: ['3.12', '3.13']
    steps:
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.py }}
      - uses: astral-sh/setup-uv@v6
      - uses: pnpm/action-setup@v6
        with:
          version: ${{ inputs.pnpm }}
      - run: echo
"""
    assert found("tools/.github/workflows/ci.yml", text) == [
        (6, "node", (20,), False),
        (3, "node", (26,), False),
        (9, "python", (3, 12), False),
        (9, "python", (3, 13), False),
        (20, "pnpm", None, False),
    ]


@pytest.mark.parametrize(
    "path",
    [
        "plans/a/Dockerfile",
        "tools/plans/a/Dockerfile",
        "templates/a/Dockerfile",
        "tools/x/tests/data/Dockerfile",
        "skills/s/output/Dockerfile",
        "infra/ai-logs/docker/x/Dockerfile",
        "docs/node.md",
    ],
)
def test_ignores_excluded_paths_and_prose(path: str) -> None:
    assert found(path, "FROM node:20\n") == []


def test_reads_kits_but_no_other_template() -> None:
    mise = '[tools]\nterraform = "1.15.0"\n'
    kit = "templates/core/kit-terraform-aws/references/mise.toml"
    report = check({kit: mise, "templates/core/plans/mise.toml": mise})
    assert len(report.errors) == 1
    assert report.errors[0].startswith(f"{kit}:2: terraform 1.15.0 is a banned version")


def test_unparsable_file_is_a_warning() -> None:
    report = check({"a/package.json": "{", "b/mise.toml": '[tools]\nnode = "26"\n'})
    assert report.errors == []
    assert len(report.warnings) == 1
    assert report.warnings[0].startswith("a/package.json: cannot be read")


# --- Ranges ---


@pytest.mark.parametrize(
    ("spec", "floor"),
    [
        (">=22", (22,)),
        ("^20.1.0 || >=22", (20, 1, 0)),
        ("20.x", (20,)),
        ("18 - 22", (18,)),
        (">20", (21,)),
        (">=22 <27", (22,)),
        ("<23", (0,)),
        ("*", (0,)),
    ],
)
def test_npm_floor(spec: str, floor: cv.Version) -> None:
    assert cv.npm_floor(spec) == floor


@pytest.mark.parametrize(
    ("spec", "floor"),
    [(">=3.11", (3, 11)), ("<4,>=3.9", (3, 9)), ("~=3.12", (3, 12)), ("<3.14", (0,))],
)
def test_python_floor(spec: str, floor: cv.Version) -> None:
    assert cv.python_floor(spec) == floor


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ((0, 13, 15), True),
        ((0, 13), True),
        ((0, 13, 14), False),
        ((0, 14, 0), False),
        ((0, 14), False),
    ],
)
def test_in_range(version: cv.Version, expected: bool) -> None:
    assert cv.in_range(version, ">=0.13.15,<0.14") is expected


# --- Comparing ---


def test_going_back_to_node_20_fails() -> None:
    assert check({"a/Dockerfile": "FROM node:26-slim\n"}).errors == []
    assert check({"a/Dockerfile": "FROM node:20-slim\n"}).errors == [
        "a/Dockerfile:1: node node:20-slim is a banned version (20 and older): end of life"
    ]


@pytest.mark.parametrize(
    ("path", "text"),
    [
        ("a/package.json", '{"engines": {"node": ">=20"}}'),
        ("a/package.json", '{"engines": {"node": ">=18"}}'),
        ("a/pyproject.toml", '[project]\nrequires-python = ">=3.10"\n'),
        ("a/pyproject.toml", '[project]\nrequires-python = ">=3"\n'),
        ("mise.toml", '[tools]\nterraform = "1.15.8"\n'),
        (API, '{"platform": {"apiRuntime": "node:20"}}'),
        (
            ".github/workflows/a.yml",
            "jobs: {a: {steps: [{uses: actions/setup-node@v4, with: {node-version: 20}}]}}",
        ),
    ],
)
def test_banned_versions_are_errors(path: str, text: str) -> None:
    report = check({path: text})
    assert len(report.errors) == 1
    assert report.warnings == []


def test_floor_above_the_ban_is_not_a_mismatch() -> None:
    report = check(
        {
            "a/package.json": '{"engines": {"node": ">=22"}}',
            "a/pyproject.toml": '[project]\nrequires-python = ">=3.11"\n',
        }
    )
    assert (report.errors, report.warnings) == ([], [])


def test_mismatch_and_unreadable_versions_are_warnings() -> None:
    text = "FROM node:24\nFROM python:3\nFROM node:latest\nRUN npm i -g pnpm@12.28.0\n"
    text += "COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uv\n"
    report = check({"a/Dockerfile": text})
    assert report.errors == []
    assert report.warnings == [
        "a/Dockerfile:1: node node:24, expected 26",
        "a/Dockerfile:3: node 'node:latest' names no version",
        "a/Dockerfile:4: pnpm 12.28.0, expected 12.29.0",
        "a/Dockerfile:5: uv ghcr.io/astral-sh/uv:0.14.0, expected >=0.13.15,<0.14",
    ]


def test_exception_covers_only_its_version_and_path() -> None:
    files = {API: '{"platform": {"apiRuntime": "node:22"}}'}
    report = check(files, CONFIG)
    assert (report.errors, report.warnings) == ([], [])

    report = check({**files, "a/Dockerfile": "FROM node:22\n"}, CONFIG)
    assert report.warnings == ["a/Dockerfile:1: node node:22, expected 26"]

    report = check({API: '{"platform": {"apiRuntime": "node:24"}}'}, CONFIG)
    assert len(report.warnings) == 2  # the mismatch, and the exception that matches nothing
    assert "matches no such declaration" in report.warnings[1]


def test_exception_past_review_is_only_a_warning() -> None:
    files = {API: '{"platform": {"apiRuntime": "node:22"}}'}
    assert check(files, CONFIG, dt.date(2027, 1, 31)).warnings == []
    report = check(files, CONFIG, dt.date(2027, 2, 1))
    assert report.errors == []
    assert report.warnings == [
        "registry/versions.yaml: exception node 22 was due for review by 2027-01-31"
    ]


# --- registry/versions.yaml and the sources of truth ---

VALID = """
policy: { upgrade_before_eol_months: 6, cooldown_days: 7, terraform_max_series_behind: 2 }
banned:
  - { tool: python, up_to: "3.10", reason: old }
exceptions:
  - { tool: node, version: "22", paths: [a], reason: cloud, review_by: 2027-01-31 }
advisories:
  - { id: GHSA-1, reason: pinned, review_by: 2027-02-28 }
monthly_hold:
  npm:
    - { names: [ai], used_by: [a], reason: no tests }
"""


def load(tmp_path: Path, text: str) -> Config:
    path = tmp_path / "versions.yaml"
    path.write_text(text, encoding="utf-8")
    return cv.load_config(path)


def test_load_config(tmp_path: Path) -> None:
    config = load(tmp_path, VALID)
    assert config.banned == (Banned("python", (3, 10), "old"),)
    assert config.exceptions == (ExceptionEntry("node", (22,), ("a",), dt.date(2027, 1, 31)),)
    assert config.advisories == (cv.AcceptedAdvisory("GHSA-1", dt.date(2027, 2, 28)),)


def test_advisory_past_review_is_only_a_warning() -> None:
    config = Config((), (), (cv.AcceptedAdvisory("GHSA-1", TODAY),))
    assert check({}, config).warnings == []
    assert "GHSA-1 was due" in check({}, config, TODAY + dt.timedelta(days=1)).warnings[0]


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"3.10"', "3.10", "quoted version"),
        (", reason: old", "", "reason is required"),
        (", review_by: 2027-01-31", "", "review_by must be a date"),
        ("reason: cloud, ", "", "reason is required"),
        ("tool: node", "tool: nodejs", "tool must be one of"),
        ("cooldown_days: 7, ", "", "policy.cooldown_days"),
        ("names: [ai]", "names: ai", "names: expected a non-empty list"),
        (", reason: no tests", "", "reason is required"),
        ("reason: pinned, ", "", "id and reason are required"),
        (", review_by: 2027-02-28", "", "review_by must be a date"),
    ],
)
def test_load_config_rejects(tmp_path: Path, old: str, new: str, message: str) -> None:
    assert old in VALID
    with pytest.raises(ValueError, match=message):
        load(tmp_path, VALID.replace(old, new))


def test_real_ssot_and_sources_of_truth_load() -> None:
    assert {entry.tool for entry in cv.load_config().banned} >= {"node", "python", "terraform"}
    truth = cv.load_truth(cv.read_text(cv.REPO_ROOT))
    assert set(truth.versions) == {"node", "pnpm", "python", "terraform"}


def test_missing_source_of_truth_is_an_error() -> None:
    with pytest.raises(ValueError, match="mise.toml: no version of node"):
        cv.load_truth({"mise.toml": '[tools]\nterraform = "1.17.3"\n'}.get)
