---
type: Plan
status: implementing-in-progress
steps:
  add-tests: done # 足りないテストを足し、比較の基準を取る
  split-modules: done # `ClineAdapter` を保存形式ごとのモジュールに分ける（動作は変えない）
  shrink-functions: done # 分けた先の長い関数を小さくする
  wrap-up: paused
---

# Cline のログアダプタを保存形式ごとに分ける

## やること

- `agent-logs` の `ClineAdapter`（564 行）を、SDK セッションと旧タスク形式の 2 つの読み取りに分ける。[static-analysis](../maintenance/docs/static-analysis.md) の大きさの表から読んで、「2 つの責務を持つ」と判定したもの。
- 分けるだけでは関数の認知的複雑度（`iter_sessions` 77・`_sdk_events` 76・`_sdk_session` 61・`_legacy_session` 54・`_legacy_events` 44）が下がらないので、続けて関数も小さくする。
- CLI の出力・警告・読むファイルは変えない。

### 分け方

`adapters/cline.py` をパッケージ `adapters/cline/` にする。

| モジュール    | 持つもの                                                                                                                        |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `__init__.py` | `ClineAdapter`。ルートの解決、`detect`、一覧の順序と重複の除外、`iter_events` の振り分け。今のモジュール docstring もここに残す |
| `sdk.py`      | SDK 形式: 索引 DB の行、セッションの組み立て、メッセージからイベントへの変換、旧タスクへの参照（`_legacy_ids`）                 |
| `legacy.py`   | 旧タスク形式: 置き場所の一覧、`taskHistory.json`、セッションの組み立て、`ui_messages.json` からイベントへの変換                 |
| `common.py`   | 両方が使うもの: JSON の読み込み（秘密のファイル名の拒否と再試行を含む）、値の変換、タイトル、件数・トークン・時刻の集計         |

依存の向きは `__init__` → `sdk`・`legacy` → `common` の一方向。`sdk` と `legacy` は互いに import しない。

### 関数を小さくする方針

- `iter_sessions`: 「SDK のフォルダ」「索引 DB にだけ残る行」「旧タスク」の 3 つに分ける。
- `_sdk_session`・`_legacy_session`: ほぼ同じ集計のループを `common.py` の 1 つにまとめる。
- `_sdk_events`: assistant と user の処理、トークンの割り当てを分ける。
- `_legacy_events`: `say` と `ask` で同じ形になるイベントの組み立てだけをまとめる。種類ごとの分岐は別々に残す（下の「`say` と `ask` の違い」）。

## 読むべきファイル・実行推奨Grep

**今の動作を確認するため（優先度: 高）**

- 読む: `agent-compat/logs/agent-logs/agent_logs/adapters/cline.py` — 全体
- 読む: `agent-compat/logs/agent-logs/tests/test_cline.py` と `tests/fixtures/cline/` — 固定されている動作と、足りないケース
- 読む: `agent-compat/logs/agent-logs/AGENTS.md` — 守ること（秘密のファイルを開かない、失敗は `warn` して続ける、Junction を辿らない）

**置き場所と契約を確認するため（優先度: 中）**

- 読む: `agent-compat/logs/agent-logs/agent_logs/adapters/__init__.py` — 登録名 `agent_logs.adapters.cline:ClineAdapter`
- 読む: `agent-compat/logs/agent-logs/agent_logs/adapters/base.py` — `warn` と `tally_records`
- Grep: `adapters/cline|adapters\.cline`（全リポジトリ） — 参照の漏れ（プラン作成時は登録簿とテストだけ）

## 触るファイル

パスは `agent-compat/logs/agent-logs/` から。

- 移動: `agent_logs/adapters/cline.py` → `agent_logs/adapters/cline/__init__.py`
- 新規: `agent_logs/adapters/cline/sdk.py`・`legacy.py`・`common.py`
- 変更: `tests/test_cline.py` — 下の「先に足すテスト」
- 変更: `AGENTS.md` — 「どこに何があるか」と「アダプタを足す・直す手順」
- 自動: `pyproject.toml` のパッチ版上げ（pre-commit）。アンブレラの `uv.lock` が変われば、ポインタ更新のコミットに入れる

## 決定事項・注意点／落とし穴

| 決定                                                              | 理由                                                                                                          |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `_cline_sdk.py` のような並列のファイルではなく、パッケージにする  | 登録名と import のパスが変わらず、`adapters/` に 1 ツール 1 項目が並ぶ形も保てる                              |
| 重複の除外（SDK 側を優先）は `ClineAdapter` に残す                | 両方の形式を見て決めることなので、どちらかのモジュールに置くと相手を知る必要が出る                            |
| 読み取り側は `Adapter` を継承せず、ツール名と警告の関数を受け取る | 登録されるアダプタは 1 つのまま。モジュールから `ClineAdapter` を import すると循環する                       |
| `_int` など、ほかのアダプタにもある同名の関数は共通化しない       | このプランの対象外。7 つのアダプタに変更が広がる                                                              |
| 集計は `base.tally_records` を使わず、`common.py` に置く          | あちらは生レコードの `timestamp` を見て、トークンを足さない。Cline は変換後の `ts` を使い、トークンも合計する |
| 分割と、関数を小さくする変更はコミットを分ける                    | 分割のコミットを移動と引数化（`self.name`・`self.warn` など）だけにすれば、動作が同じことを確かめやすい       |

集計をまとめるときに残す、2 つの形式の違い:

- モデルをイベントから補うのは SDK だけ。タイトルを最初の利用者の発言から補うのは旧形式だけで、空の発言なら次の発言を見る。
- 記録済みの合計を使う条件が違う。SDK は入力と出力の合計がイベントの合計以上のとき、旧形式は値が 1 つでもあるとき。
- 合計を選んだ後も `cost` が空なら `metadata.totalCost` で補うのは SDK だけ（サブエージェントは除く）。開始時刻を履歴の `ts`、タスク ID の順で補うのは旧形式だけ。
- 会話のファイルが無ければ、どちらも件数は `None` のまま。
- 会話のファイルが壊れているとき:
  - SDK は、`<sid>.json` があれば件数 `None` で返し、記録済みの使用量も入れない。無ければ、索引 DB に行があっても一覧に出さない。
  - 旧形式は、履歴があれば空の会話として続け、件数は `0`、使用量は履歴の値になる。履歴が無ければ一覧に出さない。

`say` と `ask` の違い:

- 本文が空のとき、`say` の `text`・`completion_result` は何も出さない。`ask` の `followup`・`completion_result`・`plan_mode_respond` は、種類の名前を本文にした `system` を出す。
- `mcp_server_request_started` は、`say` では `tool_call`、`ask` では `system` になる。

一覧で残す順序と副作用:

- 順序は SDK のフォルダ → 索引 DB だけの行 → 旧タスク。`legacy_refs` は前の 2 つを全部見てから使う。
- `--since` で飛ばす SDK セッションも、`seen` と `legacy_refs` には先に入れる。後にすると、移行済みの旧タスクが二重に出る。
- 旧タスクも `--since` の判定より前に `seen` へ入れる。複数の置き場所に同じ ID があるときの結果が変わるため。
- SDK のフォルダの `legacy_refs` は `<sid>.json` の `metadata` だけから取る。セッションの組み立てでは索引 DB の `metadata_json` でも補うので、取得を 1 つにまとめない。
- 追加の `*.messages.json` の ID は `seen` に入れない。親が `--since` で外れたら、それも出さない。
- 索引 DB だけの行には、`--since` の事前判定をしない。
- `iter_sessions` はジェネレータのまま保ち、全件を読み終えるまで待たせない。
- 秘密のファイル名の拒否は、JSON を読む入口の 1 か所に残す。新しいモジュールから `read_json` で会話やメタデータを直接読む箇所を増やさない（今の `<sid>.json` と `taskHistory.json` は `read_json` のまま）。

### 先に足すテスト

分ける前のコードで通ることを確かめてから始める。

- `--since` で SDK セッションが外れても、そこから参照される旧タスクは出ない。SDK 側の更新時刻を古く、旧タスク側を新しくする（そうしないと、旧タスクが `--since` 自体で外れて空振りする）
- 会話の JSON が壊れているとき、SDK（`<sid>.json` あり・索引 DB の行だけ・どちらも無し）と旧形式（履歴あり・なし）の、件数・使用量・警告
- 旧形式の `ask`（`tool`・`command`・`use_mcp_server`・本文なしの `followup`）のイベント
- 本文が空の `say`（`text`・`completion_result`）と、`say`・`ask` それぞれの `mcp_server_request_started`

### 完了の確認

- `just --justfile agent-compat/logs/agent-logs/justfile test` が通る（プラン作成時は 54 件成功）。
- フィクスチャに対するセッションとイベントの JSON（`raw` を含む）と警告が、着手前と一致する。出力に絶対パスが入り、一覧の順序もフォルダの走査順に従うので、一時フォルダに 1 回だけ展開した同じフィクスチャに対して前後とも実行する。今のフィクスチャは警告が 0 件なので、壊れたファイルも足しておく。
- `just analyze` の「大きいクラス」から `ClineAdapter` が消え、新しい 4 ファイルがどれも「大きいファイル」に出ない。5 関数の認知的複雑度が下がっている。
- 実ログのある端末なら、`agent-logs sources`・`sessions`・`stats` の件数と警告が前後で一致する（本文は記録しない）。

## ルール更新ポイント

- `agent-compat/logs/agent-logs/AGENTS.md`: 「どこに何があるか」の表に、保存形式が複数あるツールは `adapters/<tool>/` のパッケージにすることを足す。「アダプタを足す・直す手順」の 2 にある `adapters/<tool>.py` も合わせる。
- CLI の使い方は変わらないので、`agent-logs-cli` スキルと `cline-logs` スキルは変えない。

## 進め方

- **実行主体**: メインのエージェント。
- **コミット**: `steps` の最初の 3 つをそれぞれ 1 コミットにする。すべて `agent-compat` の中でコミットし、最後にアンブレラでポインタを更新する。

## 報告事項

- 認知的複雑度の基準（15）をわずかに超える関数が 3 つ残る: `SdkReader.session` 22、`_sdk_dir_sessions` 16、`_legacy_sessions` 16。分岐の順序に意味があるので、これ以上は分けない。後続の作業は無い。

## 完了記録

- `agent-compat` のコミット: テスト `ab63b6f`、分割 `65e8620`、関数の縮小 `3088082`。
- テストは 60 件成功（着手前は 54 件。6 件を追加し、分割前のコードで通ることを確かめた）。
- 分割前の `cline.py` と出力を比べ、セッション・イベント（`raw` を含む）・順序・警告が一致した。対象は、フィクスチャに乱数で作ったログ（壊れたファイルを含む）を足したもの（147 セッション・警告 89 件、`--since` 3 通りも）と、この端末の実ログ（51 セッション・3375 イベント・警告 0 件）。
- 静的解析: 「大きいクラス」「大きいファイル」に Cline のアダプタは出ない。5 関数の認知的複雑度は 77・76・61・54・44 から、残った関数の最大で 22 になった。
