---
type: Plan Step
status: implementing-done
---

# Step 5: スキル `wrapper-dogfood`・補助スクリプト・`wrapper/dogfood/`

> [04-verify-step.md](04-verify-step.md) の続き。01〜04 の CLI フラグ（`--commit` / `--verify`）と `runs.py` を前提に書く。

## やること

Claude Code（オーケストレータ）がドッグフーディングの 1 サイクルを手順どおり回せるよう、`workflow/.claude/skills/wrapper-dogfood/` にスキルを作る。worktree の作成・ワークフローの起動・片付けをスクリプト 1 本にまとめる。改善ネタと findings の置き場 `wrapper/dogfood/` を作る。役に立つアンブレラのスキルを `.links.yaml` で見せる。

1 サイクル（SKILL.md に書く手順）:

1. 改善ネタを `wrapper/dogfood/backlog.md` から 1 つ選ぶ（安いモデルの 1 実行に収まる粒度か確かめる）
2. `dogfood.py start` で worktree（`dogfood/<slug>` ブランチ）を作り、メインのチェックアウトの `todo_runner` を `--commit --verify ... --model haiku` で起動する
3. `runs.py show <run_id>` で記録を読む（反復ごとの outcome・コミット・検証・コスト）。必要なら `--iteration N --events --prompt`。エージェントが何を考えてどのツールを呼んだかは、`runs.py` が案内する `agent-logs show claude:<session_id>`（`agent-logs-cli` スキル）で全文を読む。複数の実行をまたいで同じ失敗を探すときは `agent-logs search "<語>" --project <worktree のパス>`
4. 評価して `wrapper/dogfood/findings/<run_id>.md` を書く（成果物の評価と、ワークフローに足りなかったこと）
5. 成果物を取り込むか捨てる。取り込むときは squash して `committing` スキルでメインのブランチにコミットし、本文に `Dogfood-Run: <run_id>` を入れる
6. `dogfood.py cleanup` で worktree とブランチを片付ける
7. findings から改善ネタを backlog に足す（wrapper 自身の改善を含む）

## 読むべきファイル・実行推奨Grep

**スキルの書き方を確認するため（優先度: 高）**

- 読む: `/Users/seiwan/C/AI/skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md` — SKILL.md の書き方（frontmatter・description・分量）。書く間だけ読めばよいのでリンクはしない
- 読む: `.claude/skills/committing/SKILL.md` と `scripts/` — 同梱スクリプトを持つスキルの形と、取り込み時のコミット手順。ただしこれはアンブレラの `maintenance/plugin/skills/committing` への Junction で、リポジトリ専用スキルの手本ではない。`wrapper-dogfood` が `.claude/skills/` で初めての実ディレクトリになる
- 読む: `../maintenance/scripts/precommit/__main__.py` の SKILL.md 系のタスク（`skill-versions` / `skill-descriptions` / `skill-tags` / `skill-version-bump-check`）と `skills_plugin_index.py` — pre-commit はリポジトリ全体の `**/SKILL.md` に効くので、`wrapper-dogfood/SKILL.md` の frontmatter が自動で書き換わり、直すたびにバージョンを上げるよう求められるはず。registry に載らないスキルで落ちないかも確かめる

**リンクの足し方を確認するため（優先度: 高）**

- 読む: `.links.yaml` と [repo-layout](../../maintenance/docs/repo-layout.md)「サブモジュールを単体で開く」 — 宣言の書き方と `just links-sync`
- 読む: 見せるスキルの SKILL.md（下の「スキルの選定」で決めたもの）。SKILL.md から参照する箇所を決めるため

**起動の組み立てを確認するため（優先度: 中）**

- 読む: Step4 の最後に確かめた、worktree での pytest・ruff のコマンド（[04-verify-step.md](04-verify-step.md) の決定事項）
- 読む: `wrapper/workflows/todo_runner/AGENTS.md` — 起動方法と既定値

## 触るファイル

### 新規

- `.claude/skills/wrapper-dogfood/SKILL.md` — 上の 7 手順、各手順で見るもの、findings の分類、止める条件、やってはいけないこと
- `.claude/skills/wrapper-dogfood/scripts/dogfood.py` — 標準ライブラリだけの CLI
  - `start --slug <s> --goal <g> [--model haiku] [--max-iterations 6] [--base HEAD] [--verify-preset wrapper|none] [--verify <cmd>...]` — worktree 作成（`git -C <workflow> worktree add -b dogfood/<slug> <root>/<slug> <base>`）、検証コマンドの組み立て、`todo_runner` の起動（メインのチェックアウトの wrapper を `uv run --project <umbrella>` で）、最後に `run_id` を表示
  - `cleanup --slug <s> [--keep-branch] [--force]` — `git worktree remove`（state ファイルが残るので `--force`）とブランチ削除。ブランチ上のコミットの `Run-Id` ごとに `wrapper/dogfood/findings/<run_id>.md` があるかを確かめ、無ければ止める（`--force` で無視）。squash で取り込むので、祖先関係（マージ済みか）では判定できない
  - `list` — dogfood の worktree とブランチの一覧
- `.claude/skills/wrapper-dogfood/references/findings-template.md` — findings の書式（run_id・ブランチ・目標・モデル・反復数・コスト・結果・分類・根拠の反復とコミット・改善案と backlog への反映）
- `.claude/skills/wrapper-dogfood/references/task-ideas.md` — 改善ネタの選び方と粒度の例
- `wrapper/dogfood/README.md` — このフォルダの役割、スキルへの導線、`findings/` の命名（`<run_id>.md`）
- `wrapper/dogfood/backlog.md` — 改善ネタの一覧（初期値はラフプランの「その他（あとで）」と、task-ideas の例から 3〜5 件）
- `wrapper/dogfood/findings/.gitkeep`

### 変更

- `.links.yaml` — `agent-logs-cli`・`claude-logs-investigate`・`systematic-debugging` の Junction を足す（下の「スキルの選定」）
- `wrapper/AGENTS.md` — 「ドッグフーディング」節（`dogfood/` とスキルへの導線を 2〜3 行）
- `README.md` — wrapper の行にドッグフーディングを一言
- `docs/coding-conventions.md` — §4 に dogfood worktree の例外

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 理由                                                                                                                                                                                                                          |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| スキルは `workflow/.claude/skills/wrapper-dogfood/` に実ディレクトリで置き、Git 管理する。registry には載せない                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | ユーザーの要件。同じ `.claude/skills/` の他の項目は Junction だが、`info/exclude` はパスごとの登録なので実ディレクトリは追跡できる                                                                                            |
| 追加のスキルは `.links.yaml` で見せる（skill-tools の `install-skills` は使わない）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | このリポジトリの正規の方法。仕組みを混ぜると片方の掃除（`links-clean`）でもう片方が残る                                                                                                                                       |
| worktree の置き場所は `~/.local/share/wrapper-dogfood/worktrees/<slug>`（環境変数 `WRAPPER_DOGFOOD_ROOT` で変更可）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | アンブレラの中に置くと `rg`・`pytest` が重複して拾い、アンブレラ側の gitignore も要る。scratchpad は再起動で消え、worktree の登録だけが残る                                                                                   |
| ワークフローはメインのチェックアウトの wrapper（`config.toml`・`.env` があるほう）で動かし、`--workdir` に worktree を渡す                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | worktree には gitignore 済みの `config.toml`・`.env` が無い。直される wrapper と動かす wrapper を分ける                                                                                                                       |
| 既定は `--model haiku --max-iterations 6`。1 実行の目安は $0.5、超えそうな改善ネタは分割する                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 実測で 1 反復 $0.02〜0.05。1 回の呼び出しの上限は `config.toml` の `limits.claude.max_budget_usd` のまま（ワークフロー全体の上限は backlog の候補）                                                                           |
| `--verify-preset wrapper` は Step4 で確かめた 3 コマンド（2026-12-02、cwd が worktree のルートでも `wrapper/` でも通った）: `uv run --project <U> ruff format --config <U>/pyproject.toml <W>/wrapper`（書き換え）、`uv run --project <U> ruff check --config <U>/pyproject.toml <W>/wrapper`、`uv run --project <U> pytest <W>/wrapper -q -x -c <U>/pyproject.toml --rootdir <W> --deselect wrapper/cores/cline/test_cline_core.py::test_missing_node`（`<U>` = アンブレラ、`<W>` = worktree。`--deselect` は worktree に cline ブリッジの `node_modules` が無いため。nodeid は `--rootdir` からの相対で、絶対パスでは当たらない）。`--verify-preset <pkg>`（automation など editable のパッケージ）は `env PYTHONPATH=<worktree>/<pkg>` 付きの pytest（`automation` → `<W>/automation`、`issue_to_pr` → `<W>/issue-to-pr` で worktree 側が import されることを確認済み）。`none` は検証なし | 整形は検証で直してコミットに入れる（`--check` にするとエージェントに整形を直させることになる）。editable のパッケージは `PYTHONPATH` が無いとメインのチェックアウトを検証してしまう（[04-verify-step.md](04-verify-step.md)） |
| workdir に worktree のルート（リポジトリ全体）を渡すのを、使い捨ての dogfood worktree に限って許す                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | [coding-conventions](../../workflow/docs/coding-conventions.md) §4 は「リポジトリ全体を渡さない」。worktree はメインのチェックアウトと分かれた使い捨てで、変更はコミットとして残り捨てられる。§4 に例外として 1 行足す        |
| findings の分類は「ワークフローの欠陥」「プロンプト」「共通層・コア」「記録・観測の不足」「課題の選び方（難しすぎ・曖昧）」                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 次の改善ネタをどこに入れるか（wrapper のどこを直すか、backlog の書き方を直すか）を決めるため                                                                                                                                  |
| 取り込みは人の確認を挟む。スキルは squash の差分を見せて、ユーザーが取り込むと言ったときだけ `committing` でコミットする                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | コミットはユーザーが頼んだときだけという全体のルール。dogfood ブランチへのコミット（ワークフローが自動で行う）とは別                                                                                                          |

- `dogfood.py start` はワークフローの終了を待ち、標準出力をそのまま流す。Claude Code から使うときは Bash のバックグラウンド実行で起動し、終わったら `runs.py` を読む手順にする（長い実行でタイムアウトしないため）。
- `cleanup` の前に、worktree に残った未コミットの差分（キャンセルした回）があれば表示する。
- スキルの中で `uv run` するパス（アンブレラ・メインのチェックアウト）は、スクリプトの位置（`.claude/skills/wrapper-dogfood/scripts/` から 4 つ上がメインのチェックアウト、その親がアンブレラ）から求め、直書きしない。`git rev-parse --show-superproject-working-tree` は worktree の中では空を返すので使わない。worktree の中の `dogfood.py`（同じファイルがコミットされている）から実行されたら、アンブレラが見つからないとしてエラーで止める。
- 入れ子の起動の確認: Claude Code の Bash から claude コアを起動する形になる。`--max-iterations 1` の動作確認で、Bash のサンドボックスで `~/.local/share/wrapper-dogfood/` とアンブレラの `.git/modules/workflow/worktrees` に書けること、ネットワークが通ること、継承した `CLAUDECODE` などの環境変数で claude コアの挙動が変わらないことを確かめる。変わるならスクリプトで外す。

## スキルの選定（2026-12-02 に中身を確認）

`skill-tools search` は `OPENROUTER_API_KEY` が無く使えないため、`skill-tools list-skills` / `list-tools` から log・trace・session・debug・worktree に当たるものを拾い、SKILL.md を読んで選んだ。

| スキル・ツール                                                                           | 判断           | 理由                                                                                                                                                                                                                                        |
| ---------------------------------------------------------------------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `agent-logs-cli`（`agent-compat/_plugin/agent-compat-tools/skills/`）と `agent-logs` CLI | 見せる（必須） | `agent-logs show <session_id>` で、wrapper の claude コアのセッションをプロンプト・思考・ツール呼び出しまで読めることを実データで確認した。前方一致・`--kind tool_call`・`search --project` があり、ID からログを追う部分をこれに任せられる |
| `claude-logs-investigate`                                                                | 見せる         | `agent-logs-cli` が形式の正本として参照している（`requires_skills`）。CLI の結果がおかしいときに読む                                                                                                                                        |
| `systematic-debugging`                                                                   | 見せる         | 失敗した実行の原因を findings に書く前の切り分けの手順。汎用で、SKILL.md から「失敗した実行を評価するとき」に参照する                                                                                                                       |
| `codex-logs` / `cline-logs`                                                              | 見せない       | wrapper の codex コアは `ephemeral=True` で rollout が残らず、cline コアはブリッジ経由で cline のログに残らない（`agent-logs` で見つからないことを確認）。Codex・Cline で回すときは `events.jsonl` に頼る                                   |
| `parallel-agent-worktree`                                                                | 見せない       | Linear の issue をキューにする並行作業の手順で、今回の worktree の使い方に合わない                                                                                                                                                          |
| `claude-code-debugging`                                                                  | 見せない       | Claude Code 本体（CLI）の不調の調査用                                                                                                                                                                                                       |
| `writing-skill`                                                                          | 見せない       | SKILL.md を書く間だけパスで直接読む                                                                                                                                                                                                         |

- `agent-logs` は PATH に無い。SKILL.md とスクリプトでは `uv run --project <umbrella> agent-logs ...` で呼ぶ（`uv tool install` はしない。アンブレラの共有 venv に入っている）。
- skill-tools の `install-skills` ではなく `.links.yaml` で見せる理由は上の決定事項の表のとおり。

## 実行中に判明した変更

- `automation` / `issue-to-pr` のプリセットの pytest は `--rootdir <worktree>/<pkg>` にした。`--rootdir <worktree>` だと importlib モードがテストを `automation.tests...` と名付けて親の `automation` を仮のモジュールで隠し、`automation.__file__` が None になる。`issue-to-pr` は `tests/test_git_target.py::test_repo_root_is_the_workflow_checkout`（フォルダ名が `workflow` であることを確かめる）を `--deselect`。3 プリセットとも worktree で全件通った（2026-12-02）
- プリセットはどれも ruff format・ruff check・pytest の 3 コマンド。`--verify-preset` の既定は `none`、選択肢は `wrapper` / `automation` / `issue-to-pr` / `none`。`start` の `--` 以降は todo_runner にそのまま渡す
- 入れ子の起動は確認せずに `CLAUDECODE` / `CLAUDE_CODE_ENTRYPOINT` / `CLAUDE_CODE_SSE_PORT` と `VIRTUAL_ENV` を子の環境から外した。その状態で `--max-iterations 1` の実行（`20261202T141709Z-todo_runner-477b`、haiku・$0.039）が、サンドボックスの書き込み・検証・コミット・`runs.py` の Git の表示まで通った
- `cleanup` は Run-Id のトレーラに加え、`meta.json` の workdir / branch が一致する実行も findings の対象にする（コミットの無い実行を取りこぼさない）。未コミットの変更（state ファイル以外）も `--force` が無ければ止める
- 動作確認で、最後のタスクを終えた反復が上限の回だと `stop_reason=max_iterations` になる既存の振る舞いが見つかった（全完了の判定が次の反復の `prepare`）。直さずに `wrapper/dogfood/backlog.md` に入れた

## ルール更新ポイント

- `wrapper/AGENTS.md`: 「ドッグフーディング」節（新規）。「構成と依存の向き」に `runs.py`（wrapper 直下のエントリ。Step2 で作ったもの）も足す
- `docs/coding-conventions.md` §4: 使い捨ての dogfood worktree はルートごと workdir に渡してよい、という例外
- `README.md`（workflow/）: wrapper の行に一言
- `.claude/skills/wrapper-dogfood/SKILL.md` 自体がこのサイクルのルールの正本。`wrapper/dogfood/README.md` は置き場の説明だけにして手順を重複させない

## 進め方

- **実行主体**: メインのエージェント。SKILL.md の文面は `writing-skill` を読みながら書く。
- **TODO化**: 「`dogfood.py` とその動作確認（`start` を `--max-iterations 1` で 1 回、`cleanup`）」「SKILL.md・references」「`wrapper/dogfood/`・`.links.yaml`・ドキュメント」の 3 項目。`.links.yaml` を変えたらアンブレラのルートで `just links-sync` と `just links-check`。
