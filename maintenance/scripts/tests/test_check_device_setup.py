from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import check_device_setup as cds  # noqa: E402
from plugin_meta.util import device_setup_config as dsc  # noqa: E402

ITEM = {
    "id": "logs",
    "title": "t",
    "why": "w",
    "level": "required",
    "scope": "device",
    "checks": [{"env": "LOG_KEY"}],
    "fix": "f",
    "doc": "README.md",
    "covers": {
        "infra": ["logs"],
        "tools": ["cli"],
        "hooks": ["hook_a"],
        "env": ["LOG_KEY"],
        "local_configs": ["infra/logs/.env"],
    },
}
SETUP = {
    "version": 1,
    "items": [ITEM],
    "no_setup": [{"kind": "env", "names": ["OUT_DIR"], "reason": "r"}],
}


def setup_with(**changes: object) -> dict:
    data = copy.deepcopy(SETUP)
    data["items"][0].update(changes)
    return data


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """An umbrella whose infra/ and skills/ are plain tracked folders."""
    files = {
        "README.md": "x",
        "infra/README.md": "x",
        "infra/_umbrella/x": "x",
        "infra/.claude/x": "x",
        "infra/logs/README.md": "x",
        "registry/repo-tools.yaml": yaml.safe_dump({"tools": {"cli": {"path": "tools/cli"}}}),
        "registry/repo-hooks.yaml": "catalog: hooks/catalog.json\n",
        "hooks/catalog.json": json.dumps(
            {
                "hooks": [
                    {"id": "hook_a", "distributable": True},
                    {"id": "private", "distributable": False},
                ]
            }
        ),
        "registry/ai-tools.yaml": yaml.safe_dump(
            {"tools": {"c": {"plugins": [{"path": "skills/p", "skills_layout": "subdir"}]}}}
        ),
        "skills/p/skills/one/SKILL.md": "---\nmeta:\n  requires_env: LOG_KEY, OUT_DIR\n---\n",
        "skills/p/skills/two/SKILL.md": "---\nmeta:\n  requires_env: none\n---\n",
        "registry/local-configs.yaml": yaml.safe_dump(
            {"local_configs": [{"path": "infra/logs/.env"}]}
        ),
        "registry/device-setup.yaml": yaml.safe_dump(SETUP),
    }
    for rel, text in files.items():
        write(tmp_path / rel, text)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    return tmp_path


def test_complete_registry_has_no_errors(repo: Path) -> None:
    assert cds.check(repo) == []


def test_new_infra_folder_must_be_listed(repo: Path) -> None:
    write(repo / "infra/new/README.md", "x")
    assert cds.check(repo) == []  # untracked scratch folders do not count
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    (error,) = cds.check(repo)
    assert error.startswith("infra 'new' (infra/new/) is not listed")


def test_every_other_kind_must_be_listed(repo: Path) -> None:
    write(repo / "registry/repo-tools.yaml", "tools: {cli: {}, cli2: {}}\n")
    write(
        repo / "hooks/catalog.json",
        json.dumps({"hooks": [{"id": i, "distributable": True} for i in ("hook_a", "hook_b")]}),
    )
    write(repo / "skills/p/skills/two/SKILL.md", "---\nmeta:\n  requires_env: NEW_KEY\n---\n")
    write(
        repo / "registry/local-configs.yaml",
        yaml.safe_dump({"local_configs": [{"path": "infra/logs/.env"}, {"path": "a/.env"}]}),
    )
    errors = cds.check(repo)
    assert [e.split(" (")[0] for e in errors] == [
        "tools 'cli2'",
        "hooks 'hook_b'",
        "env 'NEW_KEY'",
        "local_configs 'a/.env'",
    ]


def test_stale_double_and_missing_doc(repo: Path) -> None:
    data = setup_with(doc="gone.md#a")
    data["items"][0]["covers"]["tools"].append("removed")
    data["no_setup"].append({"kind": "tools", "names": ["cli"], "reason": "r"})
    write(repo / "registry/device-setup.yaml", yaml.safe_dump(data))
    assert cds.check(repo) == [
        "logs: tools 'cli' is also in no_setup",
        "logs: tools 'removed' does not exist (remove or rename it)",
        "logs: doc gone.md does not exist",
    ]


def test_requires_env_must_hold_variable_names(repo: Path) -> None:
    write(
        repo / "skills/p/skills/two/SKILL.md",
        "---\nmeta:\n  requires_env: an API key set by `x auth`\n---\n",
    )
    (error,) = cds.check(repo)
    assert "is not a variable name" in error


def test_submodules_that_are_not_checked_out_are_skipped(repo: Path) -> None:
    subprocess.run(["git", "rm", "-rqf", "infra", "skills", "hooks"], cwd=repo, check=True)
    write(
        repo / ".gitmodules",
        "".join(
            f'[submodule "{n}"]\n\tpath = {n}\n\turl = https://example.com/{n}\n'
            for n in ("infra", "skills", "hooks")
        ),
    )
    write(
        repo / "registry/device-setup.yaml", yaml.safe_dump(setup_with(doc="infra/logs/README.md"))
    )
    assert cds.check(repo) == []
    # Registries in the umbrella itself are still checked.
    write(repo / "registry/repo-tools.yaml", "tools: {cli: {}, cli2: {}}\n")
    assert len(cds.check(repo)) == 1


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"extra": 1}, "unknown key 'extra'"),
        ({"level": "must"}, "level must be"),
        ({"profile": "me"}, "profile must be"),
        ({"doc": "~/x.md"}, "doc must be"),
        ({"when": {"note": "n"}}, "only optional items"),
        ({"when": {"any": [{"hook": "a", "x": "y"}]}}, "when.any takes"),
        ({"when": {"os": ["wsl"]}}, "when.os"),
        ({"covers": {"skills": ["a"]}}, "covers takes"),
        ({"checks": []}, "non-empty list"),
        ({"checks": [{"run": "rm -rf x"}]}, "unknown check kind 'run'"),
        ({"checks": [{"file": "/etc/x"}]}, "repo-relative or ~/"),
        ({"checks": [{"file": "../x"}]}, "repo-relative or ~/"),
        ({"checks": [{"file": "C:/x"}]}, "repo-relative or ~/"),
        ({"checks": [{"all_of": [{"env": "A"}, {"env": "B"}]}]}, "only inside any_of"),
        ({"checks": [{"any_of": [{"env": "A"}, {"env": "b"}]}]}, "any_of: env: must be"),
        ({"checks": [{"command": {"name": "x", "min_version": 3.11}}]}, "min_version"),
        (
            {"checks": [{"config_match": {"file": "~/x.toml", "expect": {"k": "v"}}}]},
            "expected value must be",
        ),
    ],
)
def test_parse_rejects(changes: dict, message: str) -> None:
    with pytest.raises(dsc.DeviceSetupError, match="logs: ") as exc:
        dsc.parse(setup_with(**changes))
    assert message in str(exc.value)


def test_parse_rejects_duplicate_ids_and_reasonless_exclusions() -> None:
    data = copy.deepcopy(SETUP)
    data["items"].append(copy.deepcopy(ITEM))
    data["no_setup"][0].pop("reason")
    with pytest.raises(dsc.DeviceSetupError) as exc:
        dsc.parse(data)
    assert str(exc.value).splitlines() == [
        "logs: duplicate id",
        "no_setup[0]: needs kind (infra/tools/hooks/env/local_configs), names and reason",
    ]


@pytest.mark.parametrize("secret", ["192.0.2.10", "https://logs.example.com"])
def test_load_rejects_addresses(tmp_path: Path, secret: str) -> None:
    path = tmp_path / "device-setup.yaml"
    path.write_text(yaml.safe_dump(setup_with(fix=f"send to {secret}")), encoding="utf-8")
    with pytest.raises(dsc.DeviceSetupError, match="no IP addresses or URLs"):
        dsc.load(path)
