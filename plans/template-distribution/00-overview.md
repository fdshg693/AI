---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-template-versioning.md](01-template-versioning.md) — templates に版と配布の宣言・CHANGELOG・上げ忘れ検査を入れる
- [x] [02-catalog-and-search.md](02-catalog-and-search.md) — skill-tools がテンプレートを一覧・検索できるようにする
- [x] [03-install-and-update.md](03-install-and-update.md) — skill-tools で導入・更新・衝突の解決・状態確認をできるようにする
- [x] [04-rollout.md](04-rollout.md) — 導入手順と規約文書の切り替え、アンブレラの `plans/` で実地確認
- [ ] [05-ingest-api.md](05-ingest-api.md) — 収集 API を `template` に対応させる（mailbox で mac に依頼してデプロイ）
- [ ] [06-feedback-and-telemetry.md](06-feedback-and-telemetry.md) — `feedback` と利用記録にテンプレートを含める

# テンプレートの配布と版管理 実装プラン - 概要

## 要件

- `tools/skill-tools` で `templates/core/<name>/` のテンプレートを一覧・検索・導入・更新できる。
- 各テンプレートが版を持ち、変更したら版と変更履歴を必ず更新する。このルールを文書と検査の両方で定める。
- 導入先で「どのテンプレートの、どの版が入っているか」と「更新すると何が変わるか」が分かる。
- 更新は、衝突しない限り取り込む。成果物（`plans/` の下の各プランなど）や「導入先固有の運用」の書き足しは更新を妨げず、失われもしない。
- 手元と上流の両方で変わったファイルだけを衝突とし、箇所を CLI で示す。利用者は手元を残すか、手元の変更を捨てて上流で上書きするかを選べる。
- `feedback add` と利用記録（`events.jsonl`・収集 API への送信・`projects report`）もテンプレートを扱う。

現状の問題の実例: このリポジトリの `plans/` は `core/plans` の手動コピーで、`core` 側に後から入った「目的・利用者・対象外が変わる場合」の節などが届いていない。それに気づく手段も無い。

### 対象外

- `templates/starter/` の配布（架空リポジトリの見本。`core/` だけを扱う）
- `--global` と `--mode link`（テンプレートは導入先リポジトリに実体を置き、コミットして使う）
- 同じファイルの中での行単位の自動マージ（衝突はファイル単位で判定し、箇所は表示だけする）

## 実装ステップ

1. [01-template-versioning.md](01-template-versioning.md) — AI-templates だけで完結する。ここまでで版管理のルールは単独で機能する
2. [02-catalog-and-search.md](02-catalog-and-search.md) — 読み取りだけ（`templates list`、`index`）
3. [03-install-and-update.md](03-install-and-update.md) — 書き込み（`templates install / installed / update / diff / remove`、`status`）
4. [04-rollout.md](04-rollout.md) — 文書の切り替えと実地確認
5. [05-ingest-api.md](05-ingest-api.md) — 受け側の対応。コードは Windows、AWS へのデプロイは mac
6. [06-feedback-and-telemetry.md](06-feedback-and-telemetry.md) — 送る側の対応

1 → 2 → 3 → 4 の順。5 は 1〜4 と独立で、mac の返事を待つ間に 4 を進めてよい。6 は 3 のコマンドと 5 のデプロイを前提にし、5 の確認が済むまで公開しない（受け側が知らない種別の記録は再送されずに失われる）。2 は 1 の `template.toml` の形、3 は 2 のカタログ、4 は 3 のコマンドを前提にする。

## 主要な決定事項

| 決定                                                                                                                                                                                                     | 理由                                                                                                                                                                                        |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 版は**テンプレートごと**に `core/<name>/template.toml` の `version`（semver）で持つ。リポジトリ全体の版や git タグは使わない                                                                             | 11 個のテンプレートは独立に変わる。全体の版では「自分が使う `plans` が変わったか」が分からない                                                                                              |
| 形式は TOML                                                                                                                                                                                              | templates のスクリプトは標準ライブラリだけで動かす方針で、`tomllib` で読める（YAML は PyYAML が要る）。skill-tools も読める                                                                 |
| semver は**導入先への影響**で決める。major = 既存の成果物の書き直し・移行が要る（lint が今まで通っていたものを落とす場合を含む）、minor = 導入先の作業なしで使える追加、patch = 誤字・説明・不具合の修正 | 導入先が知りたいのは「そのまま更新してよいか」だけ。`templates update` は major を既定で見送れる                                                                                            |
| 導入先のファイルを `managed` / `sectioned` / `seed` の 3 種に分け、`template.toml` で宣言する（下の表）                                                                                                  | テンプレートは導入先で育つ。スキルのようにフォルダごと置き換えると成果物と書き足しが消える                                                                                                  |
| 導入の記録は、導入先ルートの **`skill-tools.templates.lock`**（YAML、コミットする）に置く。`.skill-tools/manifest.json` には入れない                                                                     | manifest は端末ごとでコミットしない前提。テンプレートの実体はコミットされるので、別の端末で clone したときも版が分からないと困る。manifest を v5 に上げて 0.23.x 以前を止める必要も無くなる |
| 既存の `skill-tools.lock` にも混ぜない                                                                                                                                                                   | あちらは manifest の派生物で、任意機能（既定オフ）。テンプレートの記録は正本で、常に要る。schema の変更で古い skill-tools を止めることも避けられる                                          |
| 更新はファイルごとに「前回の上流・手元・新しい上流」を比べ、衝突したファイルだけを残して他は取り込む                                                                                                     | 1 つの書き換えで更新全体を止めない。判定表と解決オプションは Step 3                                                                                                                         |
| 版は手で上げ、忘れたら pre-commit で失敗させる                                                                                                                                                           | 導入先への影響は機械的に決められない                                                                                                                                                        |
| 状態は版と hash だけで判定し、lock の `source` は参考情報にする                                                                                                                                          | lock は端末間で共有する。local source の端末と GitHub source の端末が混ざっても、不一致扱いや書き換え合いにならない                                                                         |
| hash は CRLF を LF に直してから取る                                                                                                                                                                      | 導入先の `core.autocrlf` で、Windows の checkout だけが「変更あり」になるのを防ぐ                                                                                                           |
| カタログの入口は `registry/repo-templates.yaml` に 1 本置き、`templates/core` を指すだけにする。個々のテンプレートは列挙しない                                                                           | `repo-hooks.yaml` と同じ形。一覧をアンブレラにも書くと、テンプレート追加のたびに 2 リポジトリを直すことになる                                                                               |

### ファイルの 3 種

| 種類              | 例                                                         | 導入時                   | 更新時                                                                               | 手元で変更されていたら                                                 |
| ----------------- | ---------------------------------------------------------- | ------------------------ | ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------- |
| `managed`（既定） | `guides/`、`references/`、lint                             | 置く                     | 新版で置き換える。新版に無いものは消す                                               | 上流が変わっていなければ手元を残す。上流も変わっていれば衝突として示す |
| `sectioned`       | `AGENTS.md`                                                | 置く                     | 最後の見出し「導入先固有の運用」より前だけを置き換える。その見出しから末尾は常に残す | 見出しより前について `managed` と同じ                                  |
| `seed`            | `asis.md`、`profile.md`、`schema.py`、ルートの `README.md` | 無ければ置く。あれば残す | 触らない。新版で元が変わったときだけ知らせる                                         | 対象外（導入先のもの）                                                 |

衝突は `--theirs`（上流で上書き）・`--ours`（今回は手元を残す）で片付ける。導入先の都合でずっと自分で持ちたいファイルには `--local <path>` を付ける。lock に記録し、以後は `seed` と同じ扱いにする（例: Claude Code を使わないので `guides/claude-code-execution.md` を消す）。

## 変更/新規ファイル一覧

（役割と読むべき既存ファイルは各ステップを参照。`templates/`・`tools/`・`infra/` はサブモジュールなので 2 段階コミット）

### 新規

- `templates/core/<name>/template.toml`・`CHANGELOG.md`（11 個ずつ）
- `templates/core/VERSIONING.md`
- `templates/core/check_template_versions.py`・`templates/core/tests/test_check_template_versions.py`
- `registry/repo-templates.yaml`
- `tools/skill-tools/skill_tools/templates/`（`catalog.py`・`lock.py`・`merge.py`・`install.py`）
- `tools/skill-tools/skill_tools/cli/templates_cmd.py`
- `tools/skill-tools/docs/templates.md`
- `tools/skill-tools/tests/test_templates_*.py`
- `skill-tools.templates.lock`（アンブレラのルート。Step 4 の実地確認で生成）

### 変更

- `templates/`: `core/AGENTS.md`、`core/README.md`、各テンプレートの `README.md`・導入ガイド、`core/idea-exploration/AGENTS.md`・`core/repo-plans/AGENTS.md`（節の追加）、`starter/check_starters.py`・`starter/README.md`、スキル `template-create`・`template-review`
- `tools/skill-tools/`: `cli/__init__.py`、`cli/status_cmd.py`、`cli/index_cmd.py`、`cli/projects_cmd.py`、`cli/recording.py`、`cli/feedback_cmd.py`・`report_cmd.py`、`feedback/`、`projects/fleet.py`・`events.py`・`report.py`、`index/entries.py`・`build.py`、`models.py`、`install/transaction.py`（エラー文言）、docs、`CHANGELOG.md`、`pyproject.toml`
- `tools/_plugin/my-tools/skills/skill-tools-cli/`
- `infra/skill-tools-telemetry/`: `lambda/handler.py`、`tests/test_handler.py`、`README.md`
- アンブレラ: `maintenance/lefthook/submodule.yml`、`.github/workflows/umbrella-check.yml`、`maintenance/docs/skill-tools-contract.md`・`repo-ssot-pattern.md`・`repo-layout.md`、`AGENTS.md`、`README.md`、`.prettierignore`、`pyproject.toml`（ruff の `extend-exclude` と `force-exclude`）、`plans/` のテンプレート由来のファイル

## ルール更新ポイント

- `templates/core/VERSIONING.md`（Step 1、新規）: 版の上げ方・CHANGELOG の書き方・ファイルの 3 種の正本。`core/AGENTS.md` からリンクする
- `maintenance/docs/skill-tools-contract.md`（Step 2・3）: 入力契約に `repo-templates.yaml` と `template.toml` を足す
- `maintenance/docs/repo-ssot-pattern.md`・`AGENTS.md`・`README.md`（Step 2）: registry の一覧に `repo-templates.yaml` を足す
- `tools/skill-tools/docs/templates.md`（Step 3、新規）: lock の形・取り込みの判定・衝突の解決・終了コード
- `infra/skill-tools-telemetry/README.md`（Step 5）: 種別を足すときの順序

## 進め方

- **TODO化**: 各ステップを 1 つの区切りにし、中の TODO 粒度は各ステップの「進め方」に従う。
- ステップごとに、サブモジュールでコミット → アンブレラでポインタ更新、まで終えてから次へ進む。
