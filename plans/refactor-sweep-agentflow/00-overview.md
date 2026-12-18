---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-dogfood-multi-repo.md](01-dogfood-multi-repo.md) — dogfood.py を全リポジトリ対応にし、Codex コアを使えるようにする
- [x] [08-claude-model-resolution.md](08-claude-model-resolution.md) — Claude コアが claude-sonnet-5-5 で動くようにし（SDK 更新・ID 明示）、確かめる
- [x] [02-pilot-ab.md](02-pilot-ab.md) — 同じチャンクを Claude と Codex で 1 回ずつ流し、目標文の型と 1 実行の大きさを決める
- [x] [03-ruff-mechanical.md](03-ruff-mechanical.md) — ruff の bug-risk・simplification・performance・lint を一掃する
- [x] [04-unused.md](04-unused.md) — vulture・knip・ruff F401/F841 の未使用を消す（誤検知は whitelist）
- [x] [05-duplication.md](05-duplication.md) — jscpd の duplication を共通化する
- [x] [06-import-cycles.md](06-import-cycles.md) — mcps/memo の import 循環を解く
- [ ] [07-complexity-hotspots.md](07-complexity-hotspots.md) — ホットスポット上位の関数を分割する
- [ ] [99-wrap-up.md](99-wrap-up.md) — Claude と Codex の比較のまとめ・スキルと backlog への反映・後片付け

# finding-refactor-targets の指摘を agentflow で一掃する - 概要

## 要件

- `just analyze`（[finding-refactor-targets](../../maintenance/plugin/skills/finding-refactor-targets/SKILL.md)）の指摘を、カテゴリ × リポジトリのチャンク単位で `agentflow todo_runner` に直させる。1 STEP = 1 カテゴリ（複数の実行）。
- エージェントは Claude（`sonnet`）と Codex（`gpt-6.1-terra`）だけを使い、実行数を半々にして精度・手戻り・トークンを比べる。
- agentflow のドッグフーディングも兼ねる。全実行に findings を書き、agentflow 自身の欠陥は backlog に回す。
- 各 STEP で気になった点（直しきれなかった指摘・誤検知・agentflow の欠陥への対処など）は、新しい STEP ファイルとして足し、次の STEP として処理する（[進め方](#進め方)）。

## 実装ステップ

1. [01-dogfood-multi-repo.md](01-dogfood-multi-repo.md) — dogfood.py に `--repo`・`--goal-file`・汎用の検証プリセットを足す。Codex のモデルを `config.toml` に入れ、`codex login` と実 ID を確かめる（メインのエージェントが直す。agentflow は使わない）
2. [02-pilot-ab.md](02-pilot-ab.md) — 小さいチャンク 1 つを Claude と Codex で別々の worktree に流し、差分を比べて片方を取り込む。目標文のテンプレートと 1 実行の上限をここで決める
3. [03-ruff-mechanical.md](03-ruff-mechanical.md) — ruff の B904・B905・SIM105・PERF401 など（約 230 件）。リポジトリごとに実行を分ける
4. [04-unused.md](04-unused.md) — unused（約 130 件）。消す前に動的呼び出し・エントリポイントの確認を目標文に入れる
5. [05-duplication.md](05-duplication.md) — duplication（100 件）。共通関数の形と置き場所はメインのエージェントが決めて目標文に書く
6. [06-import-cycles.md](06-import-cycles.md) — dependency（mcps/memo の 13 件）。解き方はメインのエージェントが決める
7. [07-complexity-hotspots.md](07-complexity-hotspots.md) — ホットスポット（関数）の上位から、テストのあるものを選んで分割する
8. 実行中に足した STEP（`08-*.md` 以降。下の「STEP の追加」）
   - [08-claude-model-resolution.md](08-claude-model-resolution.md) — Step 1 で `sonnet` が退役した旧 ID に解決された。SDK を上げ、ID を明示し、確認の実行をする（Step 2 の前）
9. [99-wrap-up.md](99-wrap-up.md) — 比較のまとめ、finding-refactor-targets・agentflow-dogfood スキルと backlog への反映、後片付け

## 主要な決定事項

| 決定                                                                                                                                                                                                               | 理由                                                                                                                                                                                      |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 起動は dogfood.py を拡張して使う（`--repo <アンブレラからの相対パス>`）。agentflow CLI を手で起動しない                                                                                                            | worktree・`dogfood/<slug>` ブランチ・`--commit`・findings の確認・cleanup の仕組みをそのまま全リポジトリで使え、道具自体のドッグフードにもなる（ユーザーの選択）                          |
| agentflow は全実行でメインのチェックアウトのコードで動かす（dogfood.py の `--runner main`）                                                                                                                        | Step 3〜7 は agentflow 自身も直す。直される側のコードでワークフローを動かすと、欠陥と変更の影響が混ざる                                                                                   |
| 1 実行 = 1 リポジトリ・1 カテゴリ・10 タスク（1 タスク 2〜3 ファイル）まで。`--max-iterations` はタスク数 + 2（Step 2 で決め、Step 3 で見直した。[02-pilot-ab.md](02-pilot-ab.md) の「決めたテンプレートと上限」） | dogfood.py は worktree を 1 リポジトリにしか作れない。スキルの既定の粒度（1〜3 ファイル）より大きいのは「ある程度のチャンク」を試すため。大きすぎれば Step 2 で縮める                     |
| 対象の選定・目標文・取り込みの判断はメインのエージェントが行い、エージェントには目標文に書き切った書き換えだけをさせる                                                                                             | finding-refactor-targets の「ランキング上位を順に機械的に書き換えない」を守る。agentflow のエージェントは会話を知らず、判断の余地が大きいほど結果がぶれる（agentflow-cli スキル「向く」） |
| Claude は `sonnet`、Codex は `gpt-6.1-terra`（どちらも `registry/models.yaml` の daily）。complex（opus・gpt-6.2-sol）は使わない                                                                                   | 同じ役割どうしで比べる。terra の実 ID は未確認なので Step 1 で `codex debug models` で確かめる                                                                                            |
| モデルの割り当ては、同じ STEP の中でリポジトリ（実行）ごとに交互にし、STEP をまたいで同じリポジトリの担当モデルを入れ替える。各 STEP の割り当て表に記録する                                                        | カテゴリをそろえて比べられる。リポジトリの難しさの差がモデルの差に混ざるのを減らす。Step 2 だけは同じチャンクを両方で流す                                                                 |
| 比べる指標は、指摘の解消率（`just analyze --only <tool>` の前後）・検証の最終結果・取り込み時の手直し量・反復数・トークン（Codex は USD が取れない）・所要時間                                                     | Codex コアは `cost_usd` が常に null。USD だけでは比べられない                                                                                                                             |
| `# noqa`・`EXCLUDE_PATTERNS` への追加・`intentional-copy` の書き換え・SKILL.md の編集は目標文で禁止する                                                                                                            | finding-refactor-targets の「やらないこと」と static-analysis の「誤検知の扱い」                                                                                                          |
| 取り込みは squash して対象リポジトリの作業ブランチ（`wsl`）にコミットし、サブモジュールならアンブレラでポインタを更新する（2 段階）                                                                                | dogfood スキルの取り込み手順と repo-layout の「サブモジュール」                                                                                                                           |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照。リファクタの対象ファイルは各 STEP の開始時に `report.json` から決めるので、ここには載せない）

### 新規

- `workflow/agentflow/dogfood/model-comparison.md` — Claude と Codex の比較（Step 99。プラン削除後も残す）
- `workflow/agentflow/dogfood/findings/<run_id>.md` — 実行ごとの findings（全 STEP）
- `plans/refactor-sweep-agentflow/progress/*.md` — STEP ごとの割り当て・比較の数値
- `plans/refactor-sweep-agentflow/08-*.md` 以降 — 実行中に足す STEP
- `maintenance/scripts/analysis/whitelist/` の追記（Step 4。既存ファイルへの追記で済めば新規は無し）

### 変更

- `workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py`・`SKILL.md`・`references/task-ideas.md`（Step 1・99）
- `workflow/agentflow/config.toml`（gitignore。Codex のモデルと `limits.codex` を足し、`max_budget_usd` を下げる。Step 1）
- `registry/models.yaml`（Step 1。`gpt-6.1-terra` の codex surface に `verified_at`）
- `maintenance/docs/static-analysis.md`（Step 4・5、必要なら）
- `mcps/memo/src/memo/AGENTS.md`・`infra/`・`migrations/`・`server/mcp/` の `AGENTS.md`、`mcps/memo/docs/`（Step 6）
- `workflow/agentflow/dogfood/README.md`・`workflow/.claude/skills/agentflow-dogfood/references/task-ideas.md`（Step 99）
- `workflow/agentflow/dogfood/backlog.md`（各 STEP・99）
- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`（Step 99）
- 各 STEP で決めたリファクタ対象（`tools/`・`agent-compat/`・`skills/`・`workflow/`・`mcps/`・`templates/`・`infra/`・`site/`・アンブレラの `maintenance/`）

## ルール更新ポイント

- `workflow/.claude/skills/agentflow-dogfood/SKILL.md`（Step 1・99）: `--repo`・`--runner`・`--goal-file`・新しい検証プリセット、サブモジュールを対象にしたときの取り込み（2 段階コミット）、frontmatter の前提と description を足す・直す（Step 1）。手順 1 の費用の目安（Step 99）。`meta.version` を上げる
- `workflow/.claude/skills/agentflow-dogfood/references/task-ideas.md`（Step 99）: 大きいチャンクの上限、Codex はシェルを持つことの書き分け
- `mcps/memo/src/memo/AGENTS.md`（Step 6）: 依存の向きを変えた場合
- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`（Step 99）: 「機械的な指摘を agentflow でまとめて直す」場合の流し方（チャンクの切り方・目標文の型・どのモデルが向いたか）を、この試行の結論に基づいて足す。`meta.version` を上げる
- `maintenance/docs/static-analysis.md`（Step 4・99、必要なら）: whitelist の運用で決めたことがあれば「誤検知の扱い」に足す

## 進め方

- **実行主体**: Step 1 と各 STEP の「選定・目標文・レビュー・取り込み」はメインのエージェント。書き換えは agentflow（dogfood.py 経由）。dogfood.py はバックグラウンドで起動し、完了の通知を待つ。同時に走らせる実行は 2 本まで（別リポジトリ・別 worktree なら衝突しない）。
- **TODO化**: 1 実行 = 1 TODO（起動 → 記録を読む → findings → 取り込み → cleanup まで）。STEP の最後に「トリアージ」を 1 TODO 置く。

### 各 STEP の共通手順

1. **前提**: 対象リポジトリの作業ブランチがクリーンで、前の STEP の取り込みがコミット済み。`just analyze` を流し直す（前の STEP でコードが変わっている）。
2. **選定**: `report.json` の `findings` をカテゴリ・リポジトリで絞り、実行ごとの対象表（`path:line rule`）を作る。STEP ファイルの「割り当て」表に実行・リポジトリ・モデル・件数を書く。
3. **目標文**: Step 2 で決めたテンプレートに対象表・禁止事項・終わりの条件を入れ、`temp/refactor-sweep/<slug>.md` に置いて `--goal-file` で渡す。
4. **起動**: `python workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py start --repo <repo> --runner main --slug <slug> --goal-file <file> --model <sonnet|terra> --verify-preset <preset> ...`。同じリポジトリの実行は直列（前の実行を取り込んでから次を start）。別リポジトリなら 2 本まで同時に走らせてよい。
5. **記録とレビュー**: `runs show`・差分を読む。解消数は、起動前に `dogfood.py count --repo <repo> --tool <tool> [--rule <rule>]...` で件数を控え、取り込みの `merge --squash` の後・コミットの前にアンブレラで `just analyze --only <tool>` を流して同じ `count` を取り直して比べる。捨てる実行は、worktree に `uv run ruff check --config maintenance/scripts/analysis/ruff-analysis.toml --statistics <worktree>/<dir>` を流して起動前と比べる（agentflow-dogfood スキル「5. 取り込むか捨てる」）。取り込む実行でも同じ設定で触ったファイルに ruff を流し、直した跡に新しく出た指摘（SIM102 → PERF401 など）を手で直す。`agent-tooling` を触ったら、worktree の `generated/` は使わずメインで `generate` を流し直す。findings を書く。
6. **取り込み**: ユーザーに差分の要約を見せ、了承を得て squash → 対象リポジトリでコミット（本文に `Dogfood-Run: <run_id>`）→ サブモジュールならアンブレラでポインタ更新。捨てる場合も findings は残す。
7. **片付け**: `dogfood.py cleanup --repo <repo> --slug <slug>`。
8. **トリアージ**: 残った指摘・誤検知・目標文の不備・agentflow の欠陥を分ける。agentflow の欠陥は `backlog.md`、次の STEP の目標文の改善は次の STEP ファイルへ直接反映、まとまった追加作業は「STEP の追加」へ。比較の数値は `progress/` に書く。

### STEP の追加

- 追加の作業は `08-*.md`、`09-*.md`… の新しいステップファイルにし、上の実装ステータスと実装ステップの一覧に足す（`99-wrap-up.md` は常に最後）。
- 足すのは「次の STEP の前に片付けたいもの」だけ。後回しでよいものは `99-wrap-up.md` の「持ち越し」に書く。
- 追加した STEP も、元の STEP の続き番号の前に処理する（例: Step 3 のトリアージで 08 を足したら、Step 4 の前に 08 を処理する）。順番は実装ステータスの並びで表す。

### 止める条件

- 1 実行が `max_iterations` で止まり、続きから再開しても前進しない → チャンクを分けて目標文を書き直す
- 同じ種類の失敗が両方のモデルで 2 回続く → agentflow・dogfood.py の欠陥を疑い、その STEP を止めて直すのを先にする（追加の STEP にする）
- Claude の 1 実行が $3 を超えそう → 上限を上げずにチャンクを縮める。todo_runner に実行全体の予算上限は無いので、1 回あたりの `max_budget_usd`（Step 1 で 1.0 に下げる）× `--max-iterations` で抑え、実行中は `runs show` で監視する
