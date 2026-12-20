---
type: Rough Plan
status: promoted
---

# リファクタ候補 ラフプラン（2026-12-21 の `just analyze` から）

レポートの上位と大きさの表から選んでコードを読み、直す価値があると判断した 5 件。着手するものを決めたら、1 件ずつ詳細プランに分ける。挙動・CLI の出力・生成物はどれも変えない前提。

スコアは「変更回数 × 認知的複雑度」。レポートに「解析しなかったもの」は無い。

## 推奨の順番

| 順  | 対象                                                  | やること         | 主な根拠                                                 | 危険度             |
| --- | ----------------------------------------------------- | ---------------- | -------------------------------------------------------- | ------------------ |
| 1   | agent-tooling の `build.py`（1239 行・ファイル 2 位） | ファイルを分ける | 役割が 4 つ。変更の大半は登録表への追記                  | 低                 |
| 2   | skill-tools のトランザクション処理（4 か所）          | 共通化する       | 確定と復旧の同じ手順が 3 ファイルに 4 回書かれている     | 中（復旧に関わる） |
| 3   | upstream-docs-sync の `run_target`（複雑度 72）       | 関数を分ける     | 比較・保存・束ね・表示が 1 関数。テストが無い            | 中（テストが先）   |
| 4   | agentflow の `runs.py`（845 行・ファイル 1 位）       | 一部を切り出す   | コアごとの記録の読み方と、一覧・詳細の表示が同居している | 低                 |
| 5   | agentflow の agy コア `_process_event`（複雑度 67）   | 関数を分ける     | 3 種類のイベントの処理が 1 関数                          | 低〜中             |

1 を先にするのは、分け目がはっきりしていて、`generate-check` で生成物が変わっていないことを機械的に確かめられるため。4 は順位こそ 1 位だが、`runs show` は最近 2 回のリファクタで小さな関数に分けてあり、残る効果は小さい。

## 1. `build.py` を役割ごとに分ける

対象: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/build/build.py`

履歴を見た機能追加 7 件のうち 6 件が `ENTRIES` への追記を含む（残る 1 件は Copilot 用ガードの挿入）。フックを足すたびに、関係の無いインライン化の処理と同じファイルを触っている。

分け方の案（同じ `build/` の中）:

| モジュール      | 持つもの                                                               |
| --------------- | ---------------------------------------------------------------------- |
| `entries.py`    | `Entry` と `ENTRIES`                                                   |
| `hook_specs.py` | `hook.yaml` の読み込みと検証（`load_hook_spec`・`validate_specs`）     |
| `inliner.py`    | import の解決、名前の衝突の検査、`render_complete`、PEP 723 の読み取り |
| `build.py`      | カタログ、書き出しと `--check`、`build_all`、`main`                    |

- `InlineError` は全部が使う。循環 import を避けるため、依存を持たない側に置く。
- 分けた後に `build_all` も小さくする。古い生成物の片付けと、`--check` の比較を別の関数にする。
- `validate_specs` は検査が平らに並ぶだけなので、複雑度が高くてもそのまま。

注意:

- 生成物の先頭の印（`GENERATED_MARK`）と `catalog.json` の `generatedBy` に `build/build.py` のパスが入っている。この 2 つの文字列を変えると、全生成物と各リポジトリに入れたフックに差分が出る。
- justfile は `build.py` をファイルとして直接起動する。このとき `build/` が import の検索先の先頭に入るので、新しいモジュールに標準ライブラリや依存と同じ名前を付けない。import は `agent_tooling.hooks.build...` の絶対形にする。
- `hooks/AGENTS.md` と `maintenance/docs/hook-distribution.md` に「`build/build.py` の `ENTRIES`」とある。合わせて直す。

確かめ方: agent-tooling の `just test` と `just generate-check`。生成物の git 差分が 0 であること。

## 2. skill-tools のトランザクションの枠を 1 つにする

対象: `tools/skill-tools/skill_tools/install/` の次の 4 関数

- `installer.py` の `_execute_install_locked` と `execute_remove_locked`
- `link_install.py` の `execute_link_install_locked`
- `transaction.py` の `execute_file_transaction`

どれも「ジャーナルを書く → 操作を適用 → manifest を書く → `committed` にする → バックアップを消す → ジャーナルを消す。失敗したら `recover_transaction` を呼び、例外を包み直す」を自前で書いている。一部だけ直すと、復旧の動きが経路ごとにずれる。`jscpd` の指摘には出ておらず、コードを読んで見つけた。

案: 枠だけを `transaction.py` に移し、操作の組み立てと適用は各関数に残す。

- 共通にする: ジャーナルの作成、`committed` への切り替え、後片付け、失敗時の復旧と例外の包み直し。
- 続けて `execute_remove_locked`（複雑度 27）の「どの entry をどう外すか」の選別を、別の関数に出す。

残す違い:

- ジャーナルの版。ディレクトリだけなら 1、ファイルは 3、リンクを含めば 4。
- バックアップの基準。ファイルは state ディレクトリから、ほかはプロジェクトから。
- `OSError` を包むときの文言は 4 か所とも違う。
- リンクの設置は、退避した直後（リンクを作る前）に `replaced` を記録する。ディレクトリは置き換えた後。順序をそろえない。
- 捕まえるのは `Exception` だけ。Ctrl-C ではジャーナルが残り、次の実行が復旧する。

先に足すか確かめるテスト: 4 経路それぞれの「適用の途中で失敗」と「`committed` の後、片付けの途中で失敗」。リンクの復旧は `test_link_install_recovery.py` にある。ほかの経路がどこまで固定されているかは未確認。

## 3. `run_target` を段階ごとに分ける

対象: `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py`

関数の複雑度 72 は、プラン済みの Cline アダプタを除くとリポジトリで最大級。`maintenance/` にこのスクリプトのテストは見つからなかったので、**先にテストを足す**。

案:

1. 対象ファイルと前回の内容を集める
2. 差分を作って書き出す
3. 基準（snapshot と manifest）を更新する
4. 差分を束ね、索引を書く
5. 結果を表示する

1〜4 の結果をデータクラスにまとめ、5 は受け取って表示するだけにする。

テストで固定すること（一時フォルダと偽の generator で足りる見込み）:

- 初回は差分を出さず、基準だけを作る
- `--no-fetch` と generator の失敗では、基準を更新しない
- 前回あったファイルが消えたら、削除の差分が出る
- 大きすぎる差分は分割し、束には入れない
- generator が失敗しても終了コードは 0

スキルに同梱するスクリプトなので、1 ファイルのまま関数だけを分ける。

## 4. `runs.py` からコアごとの読み方を切り出す

対象: `workflow/agentflow/src/agentflow/runs.py`

- `TRANSCRIPT_CORES`・`CORE_VIEWS` と、トークン・使用量・ツールの失敗の計算（約 200 行）を別モジュールに移す。候補は `common/core_views.py`。
- コアを足すときに触るのはここ、表示を変えるときに触るのは `runs.py`、と分かれる。`workflow/agentflow/AGENTS.md` のコア追加の手順も `CORE_VIEWS` を指しているので直す。
- `_state_diffs`（複雑度 24・関数 1 位）は、写しの読み込みと差分の作成を分ければ足りる。
- 表示の関数はこれ以上分けない。切り出しても 600 行台で「大きいファイル」には残るが、行数だけを理由に分けない。
- `python -m agentflow.runs` での起動を残す（`dogfood.py` が使う）。`test_runs.py` は `runs._transcript`・`runs.Tokens` などを直接見るので、参照先を直す。
- SDK の無い環境でも読めるよう、`cores/` の実装は import しない。

## 5. agy の `_process_event` をイベントごとに分ける

対象: `workflow/agentflow/src/agentflow/cores/agy/core.py`

- `init`・`step_update`・`result` を別の関数にし、`_process_event` は振り分けだけにする。
- `step_update` は順序に意味がある。ステップ上限の事前判定 → 本文をためる → ツールの通知 → 本文の確定 → ステップを数える → トークン上限。途中で打ち切ると後ろは実行されない。
- 同じファイルの `to_result`（複雑度 34）は未読。着手するときに一緒に判断する。

## 今回は選ばなかったもの

- `agent-logs` の `ClineAdapter` — すでに [cline-adapter-split](../../cline-adapter-split.md) がある（`status: ready`）。新しい候補より先に片付けてよい。
- `infra/ai-logs/docker/archive-exporter/archive_logs.py` — VM を廃止する [ai-logs-serverless](../../ai-logs-serverless/00-overview.md) が進行中。移行後も残るかを見てから決める。
- agentflow の `common/loop.py` の `_iterate` と、cursor コアの `run` — 読んだが、状態の共有や後片付けの順序が中心で、分けると引数の受け渡しが増えそう。
- `rank_skill_risk.py` の `rank` — 複雑度 60 だが、集計の段階が順に並ぶだけ。
- `unused` の 18 件 — 多くは `infra/agent-mailbox/web` の全ファイルが「到達できない」という指摘。消す対象ではなく、knip がエントリを見つけられていない疑いがある（未確認）。
- 上位のうち `textgraph` の `check.py`、`vscode-profiles` の `apply.py`、`dogfood.py`、skill-tools の `status_cmd.py`・`source/__init__.py` はコードを読んでいない。次に調べるならここから。

## 決めてほしいこと

- どれから着手するか。推奨は 1 → 2。プラン済みの `cline-adapter-split` を先にするかも合わせて。
- 1 で、`build.build` から今の名前を再 export して残すか、テストの import を直すか。見つかった利用者はテストだけなので、直すほうがよさそう。
- 3 のテストの置き場所。`maintenance/scripts/tests/` か、スキルの隣か。
