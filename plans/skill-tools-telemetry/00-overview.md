---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-research-aws-ingest.md](01-research-aws-ingest.md) — AWS 収集 API の構成とコストの事前調査
- [x] [03-aws-ingest-infra.md](03-aws-ingest-infra.md) — 収集 API（Lambda + DynamoDB）の Terraform と Lambda 本体
- [x] [04-telemetry-client.md](04-telemetry-client.md) — skill-tools 側の送信（設定・ペイロード・outbox・イベント／FB への組み込み・docs）
- [x] [05-skill-guidance.md](05-skill-guidance.md) — スキル本文・ルールに「不具合はすぐ FB」「書く前に `feedback list` で重複確認」を書く

# skill-tools のテレメトリ（インストール履歴・FB の API 収集）実装プラン - 概要

> 元の依頼: [rough/01-initial-idea.md](rough/01-initial-idea.md)

## 要件

- インストール履歴（既存の `events.jsonl` に記録している install / update / remove 等）と `feedback add` のフィードバックを、**既定で有効**な送信で AWS の収集 API へ送る。ローカル（`events.jsonl`・FB ファイル・送信済み記録）にも引き続き残す。
- 送る情報に、設定のユーザー名（`telemetry.user`）・スキルのバージョン（`meta.version`）・skill-tools のバージョン・OS 等を含める。絶対パス・ファイル本文（FB 本文を除く）は送らない。
- ローカル FB の frontmatter と `skill-tools feedback list` は先行プラン（skill-tools-fb-and-fixes、完了・削除済み）で用意した（[skill-tools 0.16.0 で入った FB の frontmatter](../../maintenance/docs/tool-companion-skills.md#使い方フィードバックskill-tools-feedback)、実装は `tools/skill-tools/skill_tools/feedback/records.py`）。本プランはその `id`・版を使って送信する。
- `skill-tools-cli` スキルに「スキルの説明の不具合に気づいたらすぐ FB に記載する」「記載前に `feedback list` で重複確認する」を書く。
- 収集 API は AWS で、低トラフィック前提の最小コスト構成にし、悪用時のコスト上限も持たせる。

## 実装ステップ

1. [01-research-aws-ingest.md](01-research-aws-ingest.md) — Function URL / HTTP API / DynamoDB / Budgets の料金・制限の確認（完了。入口は Function URL、独自ドメインは使わない）
2. （欠番）ローカル FB の frontmatter と `feedback list` は先行プラン skill-tools-fb-and-fixes の Step2 へ移し、完了した（[skill-tools 0.16.0 で入った FB の frontmatter](../../maintenance/docs/tool-companion-skills.md#使い方フィードバックskill-tools-feedback)）
3. [03-aws-ingest-infra.md](03-aws-ingest-infra.md) — 01 の結果を前提に `infra/skill-tools-telemetry/` を作り、デプロイしてエンドポイントを確定
4. [04-telemetry-client.md](04-telemetry-client.md) — 先行プランの frontmatter・03 のエンドポイントを前提に送信を実装
5. [05-skill-guidance.md](05-skill-guidance.md) — 04 の挙動確定後に文言を書く

## 主要な決定事項

| 決定                                                                                                                                                                                                                                                                                                    | 理由                                                                                                                                                                                                                                        |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 送信は既定で有効（opt-out）。`telemetry.enabled: false` か `SKILL_TOOLS_TELEMETRY_DISABLE=1` で止める。`CI` 環境変数があるときとテスト時（conftest）は送らない                                                                                                                                          | 依頼が「デフォルトで収集」。CI・テストのノイズとネットワーク依存を避ける                                                                                                                                                                    |
| `telemetry` はグローバル設定だけで読むキー（`GLOBAL_ONLY_KEYS` に追加）。`config init` は `telemetry` を書き出さず、既定値（`enabled`・`endpoint`）はコードが持つ。書くのはユーザーが `user` 等を明示したいときだけ                                                                                     | ユーザー名・送信可否は人に紐づく設定で、プロジェクトの `skill-tools.yaml` で上書きさせない。旧版は未知のトップレベルキーで `ConfigError` になるため、既定で書き出すと同じ PC の旧版が壊れる。endpoint を書き出すと URL 変更時に古い値が残る |
| ユーザー名は `telemetry.user`。未設定なら初回に生成するランダムな `install_id`（状態ディレクトリに保存）だけで送る                                                                                                                                                                                      | 依頼の「Config のユーザー名」。未設定でも個体識別はできるようにし、OS のユーザー名など暗黙の個人情報は送らない                                                                                                                              |
| 送るのは「イベント」（`events.jsonl` と同じ操作単位）と「FB」の 2 種だけ。`index search`・`skills list` 等の利用回数は送らない。スキルは canonical ID と `meta.version`、プロジェクトは `install_id` で塩をかけたルートのハッシュ（短縮）だけ                                                           | 既存の events のプライバシー方針（絶対パスを外に出さない）を保つ。ハッシュで「何プロジェクトに入っているか」は数えられる                                                                                                                    |
| 送信はコマンド終了時に同期・短いタイムアウト（2 秒程度）で 1 回のバッチ POST。失敗分はローカルの outbox（状態ディレクトリの `telemetry/outbox.jsonl`）に残し次回再送。送信済みは `telemetry/sent.jsonl` に追記                                                                                          | 失敗がコマンドの成否・終了コードに影響しない（台帳・イベントと同じ方針）。サブプロセス常駐は Windows で扱いが重い。送った内容を利用者がローカルで確認できる＝「ローカル収集」                                                               |
| 各レコードに UUID を付け、時刻 `at` はキューに積んだ時点で確定（再送で変えない）。サーバー側は条件付き put で冪等にする。outbox は 1 レコード 1 ファイル（`telemetry/outbox/<id>.json`）にし、送れたら削除する                                                                                          | 再送で重複させない。複数プロセスが同時に flush しても、書き直し型の jsonl と違ってレコードが消えない（ロック不要）                                                                                                                          |
| AWS は Lambda Function URL + Lambda（Python 3.14, arm64）+ DynamoDB オンデマンド + CloudWatch Logs 短期保持 + AWS Budgets 通知。リージョン ap-northeast-1。API Gateway と独自ドメインは使わない                                                                                                         | 常時稼働リソースを持たず、通常利用なら月 0.01 USD 程度。予約同時実行で費用の上限を計算できる。URL は関数を作り直さない限り変わらないので、`prevent_destroy` で守る                                                                          |
| 認証はクライアント埋め込みの ingest キー（ヘッダ）＋サーバー側の検証（スキーマ・サイズ・件数上限）。キーは秘密扱いしない。費用は 3 段で抑える: 予約同時実行 2（最大 20 RPS）、1 日の書き込み単位の上限（DynamoDB のカウンタ）、Budget 超過時に SNS → 停止用 Lambda で予約同時実行を 0 にする自動停止    | 埋め込みキーは実質公開。上限まで叩かれ続けた場合の試算は約 19 USD/月（約 0.63 USD/日）。Budget の更新は 1 日最大 3 回なので、即時の上限は前の 2 段が受け持つ                                                                                |
| インフラは `infra/skill-tools-telemetry/`（infra サブモジュール）に Terraform で置き、書き方はアカウント共通の AWS 規約（`temp/aws-conventions/`、次節）と雛形に従う。既存の `site/openrouter-site/infra/` は規約より前の形なので、タグ・backend の前例にしない（Budgets の通知の書き方だけ参考にする） | 同じ AWS アカウントの費用を `RepoPath` で分けて見るため。openrouter-site は別のラフプランで規約に合わせる                                                                                                                                   |
| タグは `Repo = "AI-infra"`、`RepoPath = "AI-infra/skill-tools-telemetry"`（文字列リテラル）                                                                                                                                                                                                             | 規約の `Repo` は GitHub のリポジトリ名。コードを持つのはアンブレラ `AI` ではなくサブモジュール `AI-infra`。後から変えると費用の行が分かれるので、最初の apply 前に確定する                                                                  |
| state はアカウントの共有 state バケットに `key = AI-infra/skill-tools-telemetry/prod/terraform.tfstate` で置く（環境は `prod` の 1 つ）。state バケット・ロックテーブル・bootstrap ルートは作らない                                                                                                     | 規約の推奨。ローカル state と違い、複数の端末から扱え、端末の故障で失わない。bucket 名はアカウント ID を含むので、リポジトリに書かず `init` 時に組み立てる                                                                                  |
| `aws_ce_cost_allocation_tag` は作らない。Budget は有効化済みの `RepoPath` タグで絞る                                                                                                                                                                                                                    | `RepoPath` のコスト配分タグは aws-study が管理する。二重管理すると、こちらの destroy でアカウント全体の集計が壊れる                                                                                                                         |
| 「その場で FB」の指示は `skill-tools-cli` だけに書く（2026-12-19 にユーザーが決定）                                                                                                                                                                                                                     | アンブレラ `AGENTS.md` は全エージェントのコンテキストに常時載る。他のスキルの使用中は効かないことを受け入れる                                                                                                                               |

## AWS の共通規約

aws-study と同じ AWS アカウントを使うので、aws-study の `external/` にある規約に従う。参照用のシンボリックリンクは `temp/aws-conventions/`（gitignore 済み。この端末だけのもので、入口は `temp/aws-conventions/README.md`）。無い端末では、aws-study の `external/` へ張り直す: `ln -s <aws-study のパス>/external temp/aws-conventions`。リンク先は読むだけで、このプランからは変更しない。

| 規約                                        | このプランでの扱い                                                                                                                     |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| タグ（`tagging.md`。必須）                  | provider の `default_tags` に `Repo`・`RepoPath` を付ける。Lambda（収集用・自動停止用）のロググループは保持期間付きで先に作る（Step3） |
| state（`state_backend.md`。推奨）           | 採用する。共有 state バケット + `backend/prod.hcl`（Step3）                                                                            |
| 独自ドメイン（`domain.md`。使う場合は必須） | 使わない（Step1 で決定。Function URL に付けるには CloudFront が要る）                                                                  |
| 接続と認証（`access.md`。推奨）             | 管理用の接続は無い。収集 API は CLI からの無人送信なので IdP 認証を付けず、例外として理由を README に書く（Step3）                     |
| 機密情報（必須）                            | アカウント ID・ホストゾーン ID・ARN・IP・秘密値を、コード・tfvars・文書・コミットメッセージに書かない                                  |

同じ規約に openrouter-site を合わせる作業は、別のラフプラン [openrouter-site-aws-conventions](../openrouter-site-aws-conventions/rough/01-initial-idea.md) で扱う。互いに着手条件は無い。

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `infra/skill-tools-telemetry/`（`README.md`・`.gitignore`・`justfile`・`scripts/manage.py`・`terraform/*.tf`・`terraform/backend/prod.hcl`・`terraform/terraform.tfvars.example`・`lambda/handler.py`・`lambda/stopper.py`・`tests/`）
- `tools/skill-tools/skill_tools/telemetry/`（設定解決・ペイロード・outbox・送信）
- `tools/skill-tools/docs/telemetry.md`
- `tools/skill-tools/tests/test_telemetry.py`

### 変更

- `tools/skill-tools/skill_tools/cli/feedback_cmd.py`・`cli/__init__.py`
- `tools/skill-tools/skill_tools/config/__init__.py`・`cli/config_cmd.py`
- `tools/skill-tools/skill_tools/cli/recording.py`（イベント記録の接点から送信キューへ渡す）
- `tools/skill-tools/skill_tools/cli/skills_*.py`（install / update / manage / adopt）・`cli/store_cmd.py`・`cli/hooks.py`（`SkillChange` 等にスキルの版を持たせて渡す）
- `tools/skill-tools/skill_tools/projects/events.py`（docstring の「never sent anywhere」）
- `tools/skill-tools/tests/conftest.py`
- `tools/skill-tools/skill_tools/cli/` の各パーサーの `description`/`epilog`（`--help` が正本。`docs/cli-reference.md` は pre-commit が再生成）・`docs/configuration.md`・`docs/projects.md`・`README.md`・`skill-tools.yaml.example`・`pyproject.toml`（version）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`・`README.md`
- `maintenance/docs/tool-companion-skills.md`
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（dogfood セッションでは送信を止める）
- `tools/_plugin/my-tools/skills/CATALOG.md`（description を変えた場合の再生成）
- `registry/local-configs.yaml`（tfvars の宣言）
- `infra/README.md`・`infra/AGENTS.md`

## 計画との差分

- Step1（2026-12-19）: 入口を Lambda Function URL に確定し、独自ドメインと HTTP API を不採用にした。1 日の上限を件数から書き込み単位（1 KB）に変え、Budget Actions の案を外した（Lambda を止められないため）。更新箇所: 本書の決定事項と「AWS の共通規約」、Step3、Step4。根拠は [progress/01-research-results.md](progress/01-research-results.md)。
- Step3（2026-12-19）: デプロイと確認まで完了。応答に `rejected` を足し、クライアントの 1 回の送信を 10 件までにした。更新箇所: Step3、Step4。根拠は [progress/03-deploy-results.md](progress/03-deploy-results.md)。
- Step4（2026-12-19）: skill-tools 0.20.0 で送信を実装した。更新箇所: Step4、Step5。詳細は [progress/04-client-notes.md](progress/04-client-notes.md)。

## ルール更新ポイント

- `tools/skill-tools/AGENTS.md`（Step4）: docs 一覧に `docs/telemetry.md`（送るもの・止め方・outbox）を追加
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（Step5）: 不具合はすぐ FB／記載前に `feedback list`。`meta.version` を上げる
- `maintenance/docs/tool-companion-skills.md`（Step4）: 「`feedback add` は書き込み専用の入口で、API 呼び出しは走らせない」（52 行目付近）を、収集 API への送信を含む形に改める。`feedback list` の運用は先行プランで記載済み
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（Step4）: dogfood 実行時に `SKILL_TOOLS_TELEMETRY_DISABLE=1` を付ける
- `registry/local-configs.yaml`（Step3）: `infra/skill-tools-telemetry/terraform/terraform.tfvars` を宣言
- `infra/README.md`（Step3）: 中身の一覧に追加
- `infra/AGENTS.md`（Step3）: 「AWS の共通規約」節を足す（規約の場所、`Repo`・`RepoPath` の値、共有 state バケット、apply 前の確認）

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。03 のデプロイ（`terraform apply`）は AWS に課金リソースを作るので、plan を見せてユーザーの承認を得てから行う。destroy・state の移行も同じ。
- infra・tools・plugin はいずれもサブモジュール。各ステップでサブモジュール内コミット → アンブレラでポインタ更新の 2 段階。
