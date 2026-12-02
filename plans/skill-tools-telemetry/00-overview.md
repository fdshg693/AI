---
type: Plan
status: planning-breakdown
---

## 実装ステータス

- [ ] [01-research-aws-ingest.md](01-research-aws-ingest.md) — AWS 収集 API の構成とコストの事前調査
- [ ] [02-local-fb-frontmatter-and-list.md](02-local-fb-frontmatter-and-list.md) — ローカル FB に frontmatter を付け、frontmatter だけ読む `fb list` を追加
- [ ] [03-aws-ingest-infra.md](03-aws-ingest-infra.md) — 収集 API（Lambda + DynamoDB）の Terraform と Lambda 本体
- [ ] [04-telemetry-client.md](04-telemetry-client.md) — skill-tools 側の送信（設定・ペイロード・outbox・イベント／FB への組み込み・docs）
- [ ] [05-skill-guidance.md](05-skill-guidance.md) — スキル本文・ルールに「不具合はすぐ FB」「書く前に `fb list` で重複確認」を書く

# skill-tools のテレメトリ（インストール履歴・FB の API 収集）実装プラン - 概要

> 元の依頼: [rough/01-initial-idea.md](rough/01-initial-idea.md)

## 要件

- インストール履歴（既存の `events.jsonl` に記録している install / update / remove 等）と `--fb` のフィードバックを、**既定で有効**な送信で AWS の収集 API へ送る。ローカル（`events.jsonl`・FB ファイル・送信済み記録）にも引き続き残す。
- 送る情報に、設定のユーザー名（`telemetry.user`）・スキルのバージョン（`meta.version`）・skill-tools のバージョン・OS 等を含める。絶対パス・ファイル本文（FB 本文を除く）は送らない。
- ローカル FB に frontmatter を付け、frontmatter だけを読んで一覧する `skill-tools fb list` を用意する。FB を書く前に一覧を見て重複を避ける運用にする。
- `skill-tools-cli` スキルに「スキルの説明の不具合に気づいたらすぐ FB に記載する」「記載前に `fb list` で重複確認する」を書く。
- 収集 API は AWS で、低トラフィック前提の最小コスト構成にし、悪用時のコスト上限も持たせる。

## 実装ステップ

1. [01-research-aws-ingest.md](01-research-aws-ingest.md) — Function URL / HTTP API / DynamoDB / Budgets の料金・制限の確認（Web 調査。コードは書かない）
2. [02-local-fb-frontmatter-and-list.md](02-local-fb-frontmatter-and-list.md) — FB 保存形式の変更と `fb list`（AWS と独立。01 と並行可）
3. [03-aws-ingest-infra.md](03-aws-ingest-infra.md) — 01 の結果を前提に `infra/skill-tools-telemetry/` を作り、デプロイしてエンドポイントを確定
4. [04-telemetry-client.md](04-telemetry-client.md) — 02 の frontmatter・03 のエンドポイントを前提に送信を実装
5. [05-skill-guidance.md](05-skill-guidance.md) — 02・04 の挙動確定後に文言を書く

## 主要な決定事項

| 決定                                                                                                                                                                                                                                                                          | 理由                                                                                                                                                                                                                                        |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 送信は既定で有効（opt-out）。`telemetry.enabled: false` か `SKILL_TOOLS_TELEMETRY_DISABLE=1` で止める。`CI` 環境変数があるときとテスト時（conftest）は送らない                                                                                                                | 依頼が「デフォルトで収集」。CI・テストのノイズとネットワーク依存を避ける                                                                                                                                                                    |
| `telemetry` はグローバル設定だけで読むキー（`GLOBAL_ONLY_KEYS` に追加）。`config init` は `telemetry` を書き出さず、既定値（`enabled`・`endpoint`）はコードが持つ。書くのはユーザーが `user` 等を明示したいときだけ                                                           | ユーザー名・送信可否は人に紐づく設定で、プロジェクトの `skill-tools.yaml` で上書きさせない。旧版は未知のトップレベルキーで `ConfigError` になるため、既定で書き出すと同じ PC の旧版が壊れる。endpoint を書き出すと URL 変更時に古い値が残る |
| ユーザー名は `telemetry.user`。未設定なら初回に生成するランダムな `install_id`（状態ディレクトリに保存）だけで送る                                                                                                                                                            | 依頼の「Config のユーザー名」。未設定でも個体識別はできるようにし、OS のユーザー名など暗黙の個人情報は送らない                                                                                                                              |
| 送るのは「イベント」（`events.jsonl` と同じ操作単位）と「FB」の 2 種だけ。`search`・`list-*` 等の利用回数は送らない。スキルは canonical ID と `meta.version`、プロジェクトは `install_id` で塩をかけたルートのハッシュ（短縮）だけ                                            | 既存の events のプライバシー方針（絶対パスを外に出さない）を保つ。ハッシュで「何プロジェクトに入っているか」は数えられる                                                                                                                    |
| 送信はコマンド終了時に同期・短いタイムアウト（2 秒程度）で 1 回のバッチ POST。失敗分はローカルの outbox（状態ディレクトリの `telemetry/outbox.jsonl`）に残し次回再送。送信済みは `telemetry/sent.jsonl` に追記                                                                | 失敗がコマンドの成否・終了コードに影響しない（台帳・イベントと同じ方針）。サブプロセス常駐は Windows で扱いが重い。送った内容を利用者がローカルで確認できる＝「ローカル収集」                                                               |
| 各レコードに UUID を付け、時刻 `at` はキューに積んだ時点で確定（再送で変えない）。サーバー側は条件付き put で冪等にする。outbox は 1 レコード 1 ファイル（`telemetry/outbox/<id>.json`）にし、送れたら削除する                                                                | 再送で重複させない。複数プロセスが同時に flush しても、書き直し型の jsonl と違ってレコードが消えない（ロック不要）                                                                                                                          |
| AWS は Lambda Function URL（または HTTP API。01 で確定）+ Lambda（Python, arm64）+ DynamoDB オンデマンド + CloudWatch Logs 短期保持 + AWS Budgets 通知。リージョン ap-northeast-1                                                                                             | 常時稼働リソースを持たず、低トラフィックならほぼ無料枠に収まる。API Gateway REST・VPC・NAT は使わない                                                                                                                                       |
| 認証はクライアント埋め込みの ingest キー（ヘッダ）＋サーバー側の検証（スキーマ・サイズ・件数上限）。キーは秘密扱いしない。コストは「止める」仕組みで上限を持たせる: 1 日の書き込み件数上限（DynamoDB のカウンタ）と、Budget 超過時に Lambda の予約同時実行を 0 にする自動停止 | 埋め込みキーは実質公開。Budgets 通知・同時実行上限だけでは総量が止まらない（FB は TTL なしで積み上がる）                                                                                                                                    |
| インフラは `infra/skill-tools-telemetry/`（infra サブモジュール）に Terraform で置く。AWS の書き方は既存の `site/openrouter-site/infra/`（Budgets・tfvars・backend）を前例にし、アカウント単位のリソース（`aws_ce_cost_allocation_tag` 等）は新スタックで管理しない           | infra の置き場所の慣習。同じアカウントで共有リソースを二重管理すると destroy 時に衝突する                                                                                                                                                   |
| FB の保存ファイル名（`<YYYYMMDD-HHMMSS>[-N]-fb.md`）とディレクトリ構成は変えず、本文の前に frontmatter を足すだけ                                                                                                                                                             | `maintenance/skill-risk/dogfood.yaml`・`record_dogfood.py`・`maintenance/scripts/skill/query/rank_skill_risk.py` がファイル名形式に依存している                                                                                             |
| 「その場で FB」の指示の置き場所は **要確認**（`skill-tools-cli` だけ／アンブレラ `AGENTS.md` にも 1 行）                                                                                                                                                                      | `skill-tools-cli` だけだと、他スキルの使用中は読み込まれず効かない。`AGENTS.md` は全エージェントのコンテキストに常時載る。Step5 着手前にユーザーが決める                                                                                    |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `infra/skill-tools-telemetry/`（`README.md`・`.gitignore`・`justfile`・`terraform/*.tf`・`terraform/terraform.tfvars.example`・`lambda/handler.py`・`tests/`）
- `tools/skill-tools/skill_tools/telemetry/`（設定解決・ペイロード・outbox・送信）
- `tools/skill-tools/skill_tools/feedback/listing.py`・`cli/fb_list_cmd.py`（または `fb_cmd.py` に統合）
- `tools/skill-tools/docs/telemetry.md`
- `tools/skill-tools/tests/test_fb_list.py`・`tests/test_telemetry.py`

### 変更

- `tools/skill-tools/skill_tools/feedback/__init__.py`・`cli/fb_cmd.py`・`cli/__init__.py`
- `tools/skill-tools/skill_tools/config/__init__.py`・`cli/config_cmd.py`
- `tools/skill-tools/skill_tools/cli/recording.py`（イベント記録の接点から送信キューへ渡す）
- `tools/skill-tools/skill_tools/cli/skills.py`・`cli/store_cmd.py`・`cli/hooks.py`（`SkillChange` 等にスキルの版を持たせて渡す）
- `tools/skill-tools/skill_tools/projects/events.py`（docstring の「never sent anywhere」）
- `tools/skill-tools/tests/conftest.py`
- `tools/skill-tools/docs/commands.md`・`docs/configuration.md`・`docs/projects.md`・`README.md`・`skill-tools.yaml.example`・`pyproject.toml`（version）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`・`README.md`
- `maintenance/docs/tool-companion-skills.md`
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（dogfood セッションでは送信を止める）
- `tools/_plugin/my-tools/skills/CATALOG.md`（description を変えた場合の再生成）
- `registry/local-configs.yaml`（tfvars の宣言）
- `infra/README.md`・`infra/AGENTS.md`

## ルール更新ポイント

- `tools/skill-tools/AGENTS.md`（Step4）: docs 一覧に `docs/telemetry.md`（送るもの・止め方・outbox）を追加
- `maintenance/docs/tool-companion-skills.md`（Step2）: 「frontmatter は足さない」（81 行目付近）を改める
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（Step5）: 不具合はすぐ FB／記載前に `fb list`。`meta.version` を上げる
- `maintenance/docs/tool-companion-skills.md`（Step4）: 「`--fb` は書き込み専用で API 呼び出しは走らせない」（52 行目付近）を、収集 API への送信を含む形に改める。Step5 で `fb list` の運用を足す
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（Step4）: dogfood 実行時に `SKILL_TOOLS_TELEMETRY_DISABLE=1` を付ける
- `registry/local-configs.yaml`（Step3）: `infra/skill-tools-telemetry/terraform/terraform.tfvars` を宣言
- `infra/README.md`・`infra/AGENTS.md`（Step3）: 中身の一覧に追加

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。01 と 02 は独立なので並行してよい。03 のデプロイ（`terraform apply`）は AWS に課金リソースを作るので、plan を見せてユーザーの承認を得てから行う。
- infra・tools・plugin はいずれもサブモジュール。各ステップでサブモジュール内コミット → アンブレラでポインタ更新の 2 段階。
