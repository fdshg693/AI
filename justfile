set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

site_dir := "site/skills-site"
infra_dir := site_dir + "/infra"
azure_location := env_var_or_default("AZURE_LOCATION", "japaneast")
azure_resource_group := env_var_or_default("AZURE_RESOURCE_GROUP", "rg-ai-skill-catalog")
azure_static_site := env_var_or_default("AZURE_STATIC_SITE_NAME", "ai-skill-catalog")
github_repository := env_var_or_default("GITHUB_REPOSITORY", "fdshg693/AI")

default:
    @just --list

py-format:
    uv run ruff format .

py-format-check:
    uv run ruff format --check .

py-lint:
    uv run ruff check .

py-check: py-format-check py-lint

skills-site-check: skills-site-build skills-site-validate skills-site-test

skills-site-build:
    pnpm --filter ai-skill-catalog-site run build

skills-site-validate:
    pnpm --filter ai-skill-catalog-site run validate

skills-site-test:
    pnpm --filter ai-skill-catalog-site run test

# openrouter-site（site/openrouter-site）。先に `just openrouter-site-snapshot` でローカル用データを作る
openrouter-site-snapshot:
    pnpm --filter openrouter-site run snapshot

openrouter-site-dev:
    pnpm --filter openrouter-site run dev

openrouter-site-build:
    pnpm --filter openrouter-site run build

openrouter-site-check:
    pnpm --filter openrouter-models run typecheck
    pnpm --filter openrouter-site run typecheck
    pnpm --filter openrouter-site run test
    pnpm --filter openrouter-site run build

# tools/browser/test-sites のテストサイトを http://localhost:8080 で配信する（Ctrl+C で停止）
test-sites *args:
    uv run --no-project tools/browser/test-sites/serve.py {{args}}

infra-validate:
    az bicep build --file "{{infra_dir}}/main.bicep" --stdout > $null

azure-provision: infra-validate
    az deployment sub create --location "{{azure_location}}" --template-file "{{infra_dir}}/main.bicep" --parameters location="{{azure_location}}" resourceGroupName="{{azure_resource_group}}" staticSiteName="{{azure_static_site}}"

azure-token:
    az staticwebapp secrets list --resource-group "{{azure_resource_group}}" --name "{{azure_static_site}}" --query properties.apiKey --output tsv

azure-set-github-secret:
    az staticwebapp secrets list --resource-group "{{azure_resource_group}}" --name "{{azure_static_site}}" --query properties.apiKey --output tsv | gh secret set AZURE_STATIC_WEB_APPS_API_TOKEN --repo "{{github_repository}}"

azure-url:
    az staticwebapp show --resource-group "{{azure_resource_group}}" --name "{{azure_static_site}}" --query defaultHostname --output tsv

# Self-install this repository's hooks with the bundled skill-tools.
# Sources live in agent-tooling; installed copies are gitignored. See .claude/hooks/AGENTS.md.
# Which hooks to install is a per-machine choice: copy .claude/skill-tools.hooks.example.yaml to
# the gitignored .claude/skill-tools.hooks.yaml and edit hooks.install. hooks-install runs
# `skill-tools hooks sync`, so it also removes managed hooks dropped from that list.
hooks_cli := "uv run --project tools/skill-tools skill-tools hooks"
hooks_config := ".claude/skill-tools.hooks.yaml"

hooks-install *flags:
    {{hooks_cli}} sync --config {{ if path_exists(hooks_config) == "true" { hooks_config } else { error(hooks_config + " is missing. Copy .claude/skill-tools.hooks.example.yaml to it and edit hooks.install first") } }} {{flags}}

hooks-update *flags:
    {{hooks_cli}} update --config {{hooks_config}} {{flags}}

hooks-installed:
    {{hooks_cli}} installed

# Gitignored copies of skills for tools that only read the workspace root
# (.cline/skills, .kilo/skills, _agents/plugins/antigravity-meta). Declared by
# workspace_copies in registry/ai-tools.yaml. Run after cloning and after editing
# skills/plugins/ai-tools-knowledge; pre-commit also refreshes them.
agent-compat-sync:
    uv run --directory maintenance/scripts python -m plugin_meta.generate.generate_workspace_copies

# Junctions declared in .links.yaml. Never delete a junction with rm -rf /
# Remove-Item -Recurse; use links-clean. See maintenance/docs/repo-layout.md.
links-sync *args:
    just --justfile maintenance/scripts/justfile links-sync {{args}}

links-check *args:
    just --justfile maintenance/scripts/justfile links-check {{args}}

links-clean *args:
    just --justfile maintenance/scripts/justfile links-clean {{args}}

# --- submodules (skills / tools / agent-compat / site / workflow / infra / templates / mcps). See maintenance/docs/repo-layout.md ---

# Clone/checkout every submodule at the commit the umbrella records (run after clone and pull)
sub-init:
    git submodule update --init --recursive

# Branch, pointer and working-tree state of every submodule
sub-status:
    git submodule status
    git submodule foreach "git status --short --branch"

# Check out main in every submodule and fast-forward it from origin (leaves detached HEAD behind)
sub-sync:
    git submodule foreach "git switch main && git pull --ff-only"

# Install lefthook in every submodule (hooks come from maintenance/lefthook/submodule.yml)
sub-hooks-install:
    git submodule foreach lefthook install

# Install agent hooks into every submodule, so a session opened in the submodule alone runs
# them too. Each submodule chooses its own hooks in the gitignored
# <submodule>/.claude/skill-tools.hooks.yaml (copy .claude/skill-tools.hooks.example.yaml there);
# a submodule without it is skipped. Runs `skill-tools hooks sync` like hooks-install.
sub-agent-hooks-install *flags:
    git submodule foreach 'if [ -f .claude/skill-tools.hooks.yaml ]; then uv run --project "$toplevel/tools/skill-tools" skill-tools hooks sync --config .claude/skill-tools.hooks.yaml {{flags}}; else echo skip: no .claude/skill-tools.hooks.yaml, copy .claude/skill-tools.hooks.example.yaml there; fi'

sub-agent-hooks-update *flags:
    git submodule foreach 'if [ -f .claude/skill-tools.hooks.yaml ]; then uv run --project "$toplevel/tools/skill-tools" skill-tools hooks update --config .claude/skill-tools.hooks.yaml {{flags}}; else echo skip: no .claude/skill-tools.hooks.yaml; fi'

# --- branches: the same branch name across the umbrella and every submodule ---
# Umbrella branches never create/switch/delete submodule branches; these do it in one step.
# Every recipe takes --only SUB... to limit submodules. See maintenance/docs/repo-layout.md.

# Branch, upstream ahead/behind, dirty count and pointer state of every repository
branch-status *args:
    just --justfile maintenance/scripts/justfile branch-status {{args}}

# Local branches across repositories (* marks the current one)
branch-list *args:
    just --justfile maintenance/scripts/justfile branch-list {{args}}

# Show or set this machine/worktree's working branch name (umbrella.workBranch, not committed)
branch-work *args:
    just --justfile maintenance/scripts/justfile branch-work {{args}}

# Create a branch and switch to it everywhere; name defaults to the working branch (--from BASE)
branch-new *args:
    just --justfile maintenance/scripts/justfile branch-new {{args}}

# Switch everywhere, tracking origin/<name>; name defaults to the working branch (--create, --no-fetch)
branch-switch *args:
    just --justfile maintenance/scripts/justfile branch-switch {{args}}

# Delete a branch wherever it exists; refuses main and unmerged branches (--force, --remote)
branch-delete name *args:
    just --justfile maintenance/scripts/justfile branch-delete {{name}} {{args}}

# Push current branches with upstream set, submodules before the umbrella
branch-push *args:
    just --justfile maintenance/scripts/justfile branch-push {{args}}

# Fast-forward current branches from their upstream without leaving them (unlike sub-sync)
branch-pull *args:
    just --justfile maintenance/scripts/justfile branch-pull {{args}}
