# Step 4 実装メモ

## 実装

- `maintenance/scripts/release/build_skill_tools_help.py` — `FIX_TASKS` の `skill-tools-help-doc`（`tool-version-bump` の直後、`after=("tool-version-bump",)`、`globs=("tools/**",)`）。
  - フック内（`PRECOMMIT_ORIGIN` あり）: skill-tools がコミット元のリポジトリにあり、インデックスの版が `HEAD` と違う（または `HEAD` に無い）ときだけ、`skill_tools.cli.help_doc.render()` をプロセス内で呼んで書き直し、インデックスと違えば `git add`。失敗時は元のバイト列に戻す。
  - フック外（`precommit fix --all`・手動の `just ... skill-tools-help-doc`）: 版を比べずに書き直し、ステージしない。CI の `git submodule foreach git diff --exit-code` で生成し忘れが見える。
  - 「skill-tools がコミット元にあるか」は `origin == "tools"` ではなく `repo_git.in_origin` で判定した（テストでサブモジュール無しのリポジトリでも同じコードが通る）。
- preflight（`precommit/__main__.py`）: `tool-version-bump` のバンプ予定を 1 回だけ計算し、`bump_tool_versions.preflight_errors` と `build_skill_tools_help.preflight_errors(bumps)` の両方へ渡す。版が変わる予定（バンプ予定、またはインデックスの版が `HEAD` と違う）のとき、生成物・`skill_tools/`・`pyproject.toml` の未ステージ変更と一時インデックスを拒否する。`pyproject.toml` は計画に無かったが、手動バンプ済みで作業ツリーにさらに別の版がある場合、生成物の版がインデックスとずれるので足した。
- `maintenance/scripts/check/check_skill_tools_help.py` — `CHECK_TASKS` の `skill-tools-help-check`（`tools/skill-tools/**`）。インデックスの生成物の先頭「生成元: skill-tools X」と、インデックスの `pyproject.toml` の版を比べる。
- CI の Python: `astral-sh/setup-uv` + `uv run` はアンブレラの `.python-version`（3.13）を使うので、`--all` でも全文比較のままにした。

## 動作確認

- `uv run pytest -q tests`（maintenance/scripts）: 146 passed, 1 skipped。新規 `test_build_skill_tools_help.py` は 13 件（版の変化あり→生成・ステージ、変化なし→何もしない、別 origin→何もしない、生成物・ソース・pyproject の未ステージ→拒否、バンプ予定を版の変化として数える、一時インデックス→拒否、`precommit.preflight` 経由の拒否、フック外→再生成・ステージしない、check の版不一致、タスク順）。
- 本物のフックでのダミーコミット（tools サブモジュール、`skill_tools/cli/help_doc.py` に 1 行足す）: 0.18.2 → 0.18.3 の自動バンプと同じコミットに `docs/cli-reference.md`（先頭が 0.18.3）が入り、`precommit check` も通った。確認後にそのコミットを捨て、ダミーの `uv run` が書き換えたアンブレラの `uv.lock` も戻した。
- Step3 で懸念した版のずれは、Step3 のコミット時点で既に 0.18.2 で一致していた（生成物・`pyproject.toml` とも 0.18.2）。
