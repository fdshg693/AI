---
type: Plan Step
status: implementing-done
---

# Step 4: skill-tools 側の送信

> [00-overview.md](00-overview.md) の続き。[skill-tools 0.16.0 で入った FB の frontmatter](../../maintenance/docs/tool-companion-skills.md#使い方フィードバックskill-tools-feedback)（FB の `id`・`version`・`installed_version`）と [03-aws-ingest-infra.md](03-aws-ingest-infra.md)（エンドポイント・ingest キー）が前提。

## やること

- 設定 `telemetry:`（グローバル設定だけで読む）を追加: `enabled`（既定 `true`）、`user`（既定なし）、`endpoint`（既定は 03 で確定した URL）。環境変数 `SKILL_TOOLS_TELEMETRY_DISABLE=1`・`SKILL_TOOLS_TELEMETRY_ENDPOINT`・`SKILL_TOOLS_TELEMETRY_KEY` で上書き。`CI` があれば送らない。
- `config init` は `telemetry` を書き出さない（既定値はコードが持つ。旧版の互換性のため）。`config show` に有効/無効・理由・user・endpoint・outbox の件数を出す。
- 新パッケージ `skill_tools/telemetry/`: レコード生成・outbox（`<状態ディレクトリ>/telemetry/outbox/<id>.json`、1 レコード 1 ファイル）・送信済み記録（`telemetry/sent.jsonl`、追記のみ）・`install_id`（`telemetry/install_id`、`O_EXCL` で排他作成し、負けたら読み直す）・HTTP 送信（標準ライブラリ `urllib`、タイムアウト 2 秒）。
- スキルの版: `SkillChange` と `record_store_updates` の引数に版（catalog の `meta.version`）を足し、`cli/skills_*.py`・`cli/store_cmd.py`・`cli/hooks.py` などの呼び出し元から渡す。`events.jsonl` の `Event` にも任意フィールド `version` を足す（ローカル `projects report` でも使えるように。schema は後方互換で追加）。
- イベント: `cli/recording.py` で、同じ操作を送信キューにも積む（outbox にファイルを書く）。FB: `feedback add` の保存成功後に積む。コマンド終了時（`main` の最後）に outbox をまとめて POST し、受理された分のファイルを削除して `sent.jsonl` へ追記する。送るものが無ければ通信しない。
- `docs/telemetry.md` を新設し、送るもの・送らないもの・止め方・ローカルの記録を書く。`docs/projects.md` の「外へ送ることはありません」を改める。

## 接続先（組み込みの既定値）

- エンドポイント: `https://gjgwea5l43wvo3d2ywdut442ai0aadbp.lambda-url.ap-northeast-1.on.aws/v1/ingest`
- ingest キー（`x-ingest-key` ヘッダ）: `CtzAuaUOKL7WlZZcLYuwwCaMRR-wsBpd`（公開クライアントに埋め込む値で、秘密ではない）

## レコード形式（03 の Lambda と一致させる）

- 制約（正本は `infra/skill-tools-telemetry/lambda/handler.py`）: `id`・`install_id` は小文字の UUID。長さの上限は UTF-8 のバイト数で数える（`target` 512、`title` 1,024、`body` 32 KB など）。`at` は 2024-01-01 から 1 日先まで。未知のフィールドは捨てられる
- 共通: `schema`（1）、`id`（UUID）、`type`（`event` / `fb`）、`at`（UNIX 秒）、`user`（`telemetry.user` または null）、`install_id`、`cli_version`、`os`（`platform.system()`）、`python`（メジャー.マイナー）、`source`（`local` / `owner/repository`）
- `event`: `kind`（skill / hook）、`operation`、`target`（canonical ID / フック ID）、`version`（スキルの `meta.version`。無ければ null）、`scope`、`mode`、`agent`、`project`（`sha256(install_id + root)` の先頭 16 桁。project スコープのみ）
- `fb`: `kind`（skill / tool / workflow / hook）、`target`（スキルは canonical ID、ツールは登録キー、workflow は id、フックは ID）、`folder`（ローカルの保存先フォルダ名）、`version`、`installed_version`、`title`、`body`、`body_truncated`（切り詰めたら true）

## 読むべきファイル

**記録の既存接点を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/projects/events.py` — `Event` の形、追記の関数、呼び出し元
- 読む: `tools/skill-tools/skill_tools/cli/recording.py` — `record_skill_changes`・`record_store_updates`・`record_hook_changes` が `record_event` を呼ぶ唯一の接点。送信キューへの投入もここに足す
- Grep: `record_event` — 他の呼び出し元が無いことの確認
- 読む: `tools/skill-tools/docs/projects.md` — 記録する操作・しない操作（`--dry-run`・失敗・`reinstall` の扱い）と無効化の作法。送信はこれに揃える

**設定・CLI の作法を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/config/__init__.py` — `GLOBAL_ONLY_KEYS`・`_parse_fb` のようなセクションパーサ・`default_config_data`・状態ディレクトリ（`_state_home`）
- 読む: `tools/skill-tools/skill_tools/cli/__init__.py` の `main` — 終了処理と runlog のフック位置
- 読む: `tools/skill-tools/skill_tools/runlog/` — 「書き込み失敗がコマンドに影響しない」実装の型

**テスト環境を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/tests/conftest.py` — 状態ディレクトリの隔離方法。ここで送信無効の環境変数を全テストに付ける

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/telemetry/__init__.py`（＋必要なら `records.py`・`outbox.py`・`transport.py`）
- `tools/skill-tools/tests/test_telemetry.py` — レコード生成（パスが入らないこと）・outbox の再送と冪等・無効化の各経路・送信失敗が終了コードに影響しないこと（送信はモック）
- `tools/skill-tools/docs/telemetry.md`

### 変更

- `tools/skill-tools/skill_tools/config/__init__.py` — `TelemetryConfig`・パーサ・既定値・`GLOBAL_ONLY_KEYS`
- `tools/skill-tools/skill_tools/cli/config_cmd.py` — `config show` の表示
- `tools/skill-tools/skill_tools/cli/__init__.py` — 終了時の flush
- `tools/skill-tools/skill_tools/cli/recording.py` — イベントの送信キューへの投入。各関数先頭の `if not _enabled(): return` を、記録と送信を別々に判定する形に組み替える
- `tools/skill-tools/skill_tools/cli/skills_*.py`（install / update / manage / adopt）・`cli/store_cmd.py`・`cli/hooks.py` — 版を `SkillChange` 等に載せて渡す
- `tools/skill-tools/skill_tools/projects/events.py` — `Event.version`（任意）と docstring の「never sent anywhere」の修正
- `maintenance/docs/tool-companion-skills.md` — 「`feedback add` は API 呼び出しを走らせない」の記述を改める
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md` — dogfood 実行時に `SKILL_TOOLS_TELEMETRY_DISABLE=1`
- `tools/skill-tools/skill_tools/cli/feedback_cmd.py` — FB のキュー投入
- `tools/skill-tools/tests/conftest.py`
- `tools/skill-tools/docs/configuration.md`・`docs/projects.md`・`skill_tools/cli/` の該当パーサーの `description`/`epilog`（`--help`）・`README.md`・`AGENTS.md`・`skill-tools.yaml.example`
- `tools/skill-tools/pyproject.toml` — version を次のマイナーへ上げ、`CHANGELOG.md` に書く

## 決定事項・注意点／落とし穴

- 送信の成否・ネットワークエラー・設定エラー（`telemetry` の型不正を除く）はコマンドの終了コードを変えず、`warning:` も既定では出さない（毎回の警告はノイズ）。`config show` で outbox の滞留件数が見えれば十分。型不正は他のセクション同様 `ConfigError`。
- 送信の対象は `events.jsonl` に記録するのと同じ操作（`--dry-run`・失敗・`unchanged` は送らない）。`projects: {record: false}` でも送信は `telemetry.enabled` で独立に決める。イベント以外（`index search` 等の利用回数）は送らない。
- `at` はキューに積んだ時点で確定し、再送で変えない（サーバーの `sk` が時刻を含むため、変えると冪等にならない）。
- outbox は上限（例 1000 ファイル）を超えたら古い順に削除する。flush は複数プロセスが同時に走っても、ファイルの削除が `FileNotFoundError` になるだけで壊れない（重複送信はサーバーの冪等 put で吸収）。`sent.jsonl` もサイズでローテーション（runlog と同じ閾値の考え方）。
- サーバーの 429（予約同時実行の超過、または 1 日の上限到達）は正常な動作として扱う。outbox に残し、接続失敗と同じバックオフに入る。429 の本文は Lambda 基盤が返す場合と収集 API が返す場合で形が違うので、ステータスコードだけで判定する。403・5xx も残す。
- 202 ならバッチの全件が処理済み。応答の `rejected: [{index, id, error}]` に入ったレコードは不正なので再送せず、outbox から消して `sent.jsonl` に拒否として残す。
- 400・413 はリクエスト全体の不正で、件数・サイズを守っていれば起きない。再送しても通らないので、そのバッチは outbox から外す。
- リクエスト本文は `ensure_ascii=False` の UTF-8 で送る。既定の `\uXXXX` では日本語が 1 文字 6 バイトになり、上限内の FB 1 件でも 64 KB を超えうる。
- 送信は 1 コマンド 1 回まで。`--all-projects` で大量のイベントが出ても1 回の送信は 10 件・64 KB までにし（サーバーの上限は 50 件だが、50 件では応答に約 1.8〜2.2 秒かかりタイムアウトの 2 秒を超えうる。10 件なら約 0.5 秒）、それ以上は outbox に残して次回へ。
- `user` は送信前に長さ制限（64 文字）と制御文字除去。FB の `body` は 03 の上限に合わせて切り詰め、切り詰めた旨をフラグで送る。
- オフラインでコマンドが遅くならないよう、直前の送信が接続失敗だった場合は一定時間（例 10 分）送信を試みない（`telemetry/state.json` に時刻）。`urllib` のタイムアウトは DNS 解決に効かないため、名前解決も含めて全体の上限を守る仕組み（短いソケットタイムアウト＋バックオフ）にする。
- 初回は送信せず、stderr へ 1 度だけ「次回から送信すること・止め方」を出してキューに積むだけにする（告知より先に送らない）。2 回目以降の実行から送る。
- `repo-tools.yaml` 登録ツールはコミット時に patch 版が自動で上がる。ここでは手動で次のマイナーにし、`CHANGELOG.md` の見出しと揃える（先行プランの Step1 の手順）。
- グローバルの uv tool install 版と editable 版で状態ディレクトリは共通。`install_id` も共通になるのは意図どおり。

## 計画との差分

- Step1 の結果（2026-12-19）: 収集 API が 429 を返す条件が確定したので、ステータスコードごとの outbox の扱いを「決定事項」に足した。
- Step3 の実装（2026-12-19）: 応答形式（`rejected`）とフィールドの制約が決まったので、「レコード形式」と「決定事項」に反映した。
- Step3 のデプロイ（2026-12-19）: 「接続先」を足し、1 回の送信を実測に基づいて 10 件までにした（[progress/03-deploy-results.md](progress/03-deploy-results.md)）。

- 実装（2026-12-19）: skill-tools 0.20.0。全体の時間の上限は、短いソケットタイムアウトではなくデーモンスレッドの待ち合わせ（2 秒）で守る。`skill-tools-cli` の SKILL.md の「外へは送られない」は誤りになるので、Step5 を待たずに直した。詳細は [progress/04-client-notes.md](progress/04-client-notes.md)。

## ルール更新ポイント

- `tools/skill-tools/AGENTS.md`（このステップ）: docs 一覧に `docs/telemetry.md` を追加
- `tools/skill-tools/docs/projects.md`（このステップ）: 「外へ送ることはありません」2 か所（「プライバシー」節と `projects report` 節）を改め、`telemetry.md` へリンク
- `maintenance/docs/tool-companion-skills.md`（このステップ）: `feedback add` が送信を伴うこと
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（このステップ）: dogfood で送信を止める

## 進め方

- **実行主体**: メインが実装。
- **TODO化**: (1) 設定・`config show`、(2) telemetry パッケージ + テスト、(3) イベント・FB への組み込み + 終了時 flush、(4) docs・version の 4 TODO。
