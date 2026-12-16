---
type: Plan Step
status: implementing-done
---

# Step 1: 生成する Claude 用フックに Copilot の判定を入れる

パスは特に断りが無ければ `agent-compat/hooks/agent-tooling/` からの相対。

## やること

`build.py` が `claude:*` の Entry（16 本）を生成するとき、stdlib の import の直後（third-party の import とインライン化したモジュールより前）に、次の判定をモジュールの最上位で差し込む。「`COPILOT_CLI` が `1` で、`CLAUDECODE` が未設定か空なら、何も出力せず `raise SystemExit(0)`」。テストの環境変数の扱いも直す。生成し直し、文書を更新し、Claude Code で効き方を確かめてから、アンブレラと各サブモジュールのフックを入れ直す。

## 読むべきファイル・実行推奨Grep

**差し込む位置と制約を確かめるため（優先度: 高）**

- 読む: `agent_tooling/hooks/build/build.py`
  - `render_complete`: 生成物の組み立て順（shebang → PEP 723 → docstring → `GENERATED_MARK` → `__future__` → stdlib → third-party → インライン化したモジュール → エントリ本体）
  - `build_entry`・`build_all`: どちらも `render_complete` を呼ぶ経路。`build_entry` はテストから使われる
  - `assert_complete_contract`: 先頭の形の検査
  - `collect_stdlib_imports`・`check_name_collisions`: 判定の import が既存の束縛と食い違わないか
  - `test_builder.py` 336 行付近の一時パッケージ `claude:demo`: `os`・`sys` を import しない Claude Entry の例
- 読む: `agent_tooling/hooks/AGENTS.md`
  - 「ビルド契約」: 先頭の形・残してよい import の約束
  - 「テスト」
- Grep: `name="claude:` in `build.py`。対象の Entry は 16 本（共通 4 本 `agent_sessions`・`notify`・`nested_agents_md`・`scoped_rules` と、Claude 専用 12 本）。`kilo:stop_alert` は `adapters/claude/common` を再利用するが別の Entry なので、対象外

**テストの環境変数を確かめるため（優先度: 高）**

- 読む: `tests/claude_hooks/conftest.py`
  - `HOOK_ENV_VARS`
  - `InstalledHook.run()`: `dict(os.environ)` をコピーし、`HOOK_ENV_VARS` だけを消す。引数 `env` は値を足すことしかできない
- 読む: `tests/conftest.py`
- Grep: `os.environ` in `tests/`。生成物を環境ごと起動しているテストを洗い出す（`test_adapters.py`・`test_agent_session_adapters.py`・`test_notify_adapters.py`・`tests/claude_hooks/*`）

**影響を受けるフックを確かめるため（優先度: 中）**

- 読む: `agent_tooling/adapters/claude/stop_alert.py` — `--popup` の子プロセスは親の環境を引き継ぐので、親が判定を通れば子も通る
- 読む: `scenarios/recommend_skills/hook.yaml`・`scenarios/skill_usage_tracker/hook.yaml` の `runner` — third-party の import（`yaml` など）より前に判定を置く理由

**根拠を確かめるため（優先度: 低）**

- 読む: アンブレラの `skills/plugins/ai-tools-knowledge/skills/copilot-hooks/references/hooks.md` の「環境変数」— `COPILOT_CLI=1` が渡ること。`CLAUDE_PROJECT_DIR` も渡るので、Claude の印には使えない
- 読む: アンブレラの `maintenance/docs/hook-distribution.md` — 入れ直しの手順

## 触るファイル

### 変更

- `agent_tooling/hooks/build/build.py`
  - `render_complete` にキーワード引数（例: `copilot_guard: bool = False`）を足す。
  - `build_all` と `build_entry` の両方が、`Entry.key` の agent が `claude` のときに真を渡す。
  - 判定の文面は定数 1 つにまとめる。判定に要る `os` は、衝突しない別名で判定の中で import する（モジュールが `import os` を持っているかに頼らない）。
- `agent_tooling/hooks/generated/claude/*.py` — `generate` で作り直す（手編集しない）
- `tests/test_builder.py`
  - `claude:*` の生成物には判定があり、他エージェントの生成物（`kilo:stop_alert` を含む）には無いこと。
  - `build_entry` の結果と `build_all` の結果が同じになること。
  - `os` を import しない `claude:demo` でも、生成物が判定込みで動くこと。
- `tests/claude_hooks/conftest.py` — `HOOK_ENV_VARS` に `COPILOT_CLI`・`CLAUDECODE` を足す（Claude Code の中で pytest を流しても `CLAUDECODE=1` を引き継がないようにする）
- `tests/conftest.py` — `COPILOT_CLI` を環境から外す autouse の fixture を置く（Copilot CLI のシェルからテストを流しても、既存の生成物のテストが落ちないようにする）
- `tests/claude_hooks/test_claude_only_hooks.py`（または新規 `tests/claude_hooks/test_copilot_guard.py`）
  - 全 `generated/claude/*.py` を、`COPILOT_CLI=1` を足して `CLAUDECODE` を消した環境で流す。無出力・exit 0 で、状態ファイルを作らないこと。
  - `COPILOT_CLI=1` と `CLAUDECODE=1` の両方があるときは、これまでどおり動くこと（代表の 1〜2 本。例: `long_run_collector`）。
- `agent_tooling/hooks/AGENTS.md` — 下の「ルール更新ポイント」
- `agent_tooling/hooks/generated/README.md` — `claude/` の生成物に判定が入ることを 1 行
- アンブレラの `agent-compat/docs/differences/copilot.md`（55 行目付近）
  - 判定を入れたこと。
  - 今は Copilot が `args` を捨てるので、判定まで届かないこと。
  - 他のプロジェクトへ配ったフックには `hooks update` が要ること。
- アンブレラの `plans/copilot-followups/rough/01-initial-idea.md` — `status: promoted`（済み）

### 変更しない

- `agent_tooling/adapters/claude/*.py`（ソース）
- `.claude/settings.json`（端末ごとの生成物）
- `hook.yaml`

## 決定事項・注意点／落とし穴

| 決定                                                                        | 理由                                                                                                                                                                                                                                 |
| --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 判定は「`COPILOT_CLI` が `1`、かつ `CLAUDECODE` が未設定か空」              | Copilot のシェルから起動した Claude Code は `COPILOT_CLI` を引き継ぐ。そのフックを止めないため。逆に Claude Code の Bash から起動した Copilot は `CLAUDECODE` を引き継ぐので判定が効かないが、今と同じ状態（害は無い）なので許容する |
| 位置は stdlib の import の直後で、third-party の import より前              | `recommend_skills`（`yaml`）・`skill_usage_tracker`（PEP 723）は、依存が無い環境では third-party の import で落ちる。その前に終わらせる。インライン化したモジュールの最上位の処理よりも前になる。E402 は無視する設定になっている     |
| モジュールの最上位で `raise SystemExit(0)` し、無出力で終わる               | `main` の中では、最上位の処理が先に走ってしまう。Copilot は `preToolUse` などで exit が非 0 だと拒否として扱い、stdout がコンテキストに入るイベントもある                                                                            |
| `render_complete` に引数を足し、`build_all` と `build_entry` の両方から渡す | `render_complete` は `Entry` を受け取らないので、agent を知らない。後から挿入する方式にすると、2 つの経路で結果がずれるおそれがある                                                                                                  |
| 判定の import は判定の中に別名で閉じる                                      | 今の 16 本はたまたま全部 `import os` を持つが、ソースが変わると、ビルドは通っても実行時に `NameError` で exit 1 になりうる                                                                                                           |
| 対象は `claude:*` の Entry 全部（例外を作らない）                           | Copilot 用の `agent_sessions`・`notify` は別のアダプタがあり、Claude 版も走ると二重になる。`nested_agents_md`・`scoped_rules` は Copilot が自分で読む。ほかの Claude 専用フックも、Copilot で走らせる理由が無い                      |

- **今は判定まで届かない**: Copilot は `args` を捨てるので、スクリプト自体が起動しない。実機の Copilot では効き目を確かめられないので、テストで確かめる。ラフプランのとおり、今のログに出る `Stop` のエラーは残る。
- **`CLAUDECODE` がフックに渡るかの確認**: このセッションの Bash では `CLAUDECODE=1` がある。フックにも引き継がれるかは、手元で `just hooks-update` したあと `COPILOT_CLI=1 claude` で起動して確かめる。`agent_sessions` のレジストリ（`uv run --project agent-compat/hooks/agent-tooling agent-sessions`）にそのセッションが出れば、渡っている。出なければ判定が Claude Code まで止めているので、コミット前に Claude 側の別の印を探す。
- **生成物を import すると終わる**: 判定はモジュールの最上位で走る。`COPILOT_CLI=1` の環境で生成物を import するテスト（`test_complete_discovery_matches_source` の `_load` など。今は codex 版だけ）は `SystemExit` になる。`tests/conftest.py` の fixture で防ぐ。
- **決定性**: `test_build_all_is_deterministic` と `generate-check` が通ること。判定の文面に日時やパスを入れない。生成物は `format_with_ruff` を通るので、整形した後の形で一致する。
- **入れ直し漏れ**:
  - 生成物を変えても、アンブレラと各サブモジュールの `.claude/hooks/` は古いまま。`just hooks-update && just sub-agent-hooks-update` を最後に必ず走らせる。
  - `skill-tools hooks install` で他のプロジェクトへ配ったもの（`distributable: true`）は、そのプロジェクトで `hooks update` するまで古いまま。このプランでは追わない。`docs/differences/copilot.md` とコミットメッセージに書いておく。
- **同時作業**: `agent-compat` は `wsl` ブランチで、origin より 3 コミット先行している。着手時に状態を確かめ、他人の変更は戻さない。

## ルール更新ポイント

- `agent_tooling/hooks/AGENTS.md`
  - 「ビルド契約」: `claude:*` の生成物には、stdlib の import の直後に Copilot CLI の判定が入る。条件は `COPILOT_CLI=1`、かつ `CLAUDECODE` が未設定か空で、そのときは無出力で `SystemExit(0)` する。ソースには書かない。
  - 「Claude 専用フック」: 判定は Claude 専用フックだけでなく、共通 4 本の Claude 版にも入ることを 1 行。
  - 「GitHub Copilot」の注意: 末尾の「`args` を捨てるので走らない」に続けて、「文字列の `command` で登録されて起動しても、判定で何もしない」ことを足す。
  - 「テスト」: テストでは `COPILOT_CLI`・`CLAUDECODE` を環境から外す（conftest が受け持つ）。判定のテストは、この 2 つを明示的に足して流す。
- `agent_tooling/hooks/generated/README.md`: 上と同じ内容を生成物の説明として 1 行。

## 進め方

- **実行主体**: メインエージェント単独。ビルダーの変更が中心で、委任するほど独立した単位が無い。
- **着手前**: `uv run plans/lint_plans.py plans` を流し、`uv run plans/snapshot_plan.py plans/copilot-followups` で初版を凍結する。
- **TODO化**（1 項目 = 1 コミット。確かめてからコミットする順）:
  1. `build.py`・conftest・テスト、再生成。`generate`・`generate-check`・`test` を通す。
  2. 手元で `just hooks-update` し、`COPILOT_CLI=1 claude` で `CLAUDECODE` が渡ることを確かめる。
  3. 文書（`hooks/AGENTS.md`・`generated/README.md`・`docs/differences/copilot.md`）を書く。
  4. `agent-compat` でコミットし、アンブレラでポインタを更新する。`just sub-agent-hooks-update` を走らせ、完了記録を書く。

## 計画との差分

- 判定のテストは新規の `tests/claude_hooks/test_copilot_guard.py` に置いた（プランで許していた選択肢）。`CLAUDECODE` がフックに渡ることは、`agent-sessions` のレジストリではなく、環境を書き出すフックを入れた使い捨てプロジェクトで確かめた。詳細は [progress/01-implementation-notes.md](progress/01-implementation-notes.md)。
