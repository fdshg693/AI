---
type: Plan Step
status: implementing-done
---

# Step 7: ホットスポット上位の関数を分割する

## やること

- `report.md` の「ホットスポット（関数）」の上位から、**テストがあり、いま他の作業で触る予定が無い**関数を 4〜6 個選び、分割する。complexity の全件（約 940 件）は対象にしない。
- 関数ごとに、メインのエージェントが分割の形（取り出す関数の名前と責務、残す流れ）を決めて目標文に書く。1 実行 = 1〜2 関数。Claude と Codex を交互に。
- 2026-12-18 時点の上位の例: `workflow/agentflow/src/agentflow/runs.py` の `cmd_show`・`show_iteration`・`_state_diffs`、`tools/skill-tools/skill_tools/cli/config_cmd.py` の `_command_config_explain`・`_command_config_show`、`tools/skill-tools/skill_tools/install/manifest.py` の `_validate_entry`・`validate_manifest`、`workflow/agentflow/src/agentflow/common/loop.py` の `_iterate`。

## 読むべきファイル・実行推奨Grep

**候補を絞るため（優先度: 高）**

- 読む: `temp/static-analysis/report.md` の「ホットスポット（関数）」（開始時に流し直したもの）と `finding-refactor-targets` の「3. 1 件に絞って着手する」
- codegraph: 候補の関数の呼び出し関係と、テストからの呼び出し
- Grep: 候補の関数名を `tests/` で — テストの有無。無ければ候補から外す（テストを先に足すなら追加の STEP にする）

**分割の形を決めるため（優先度: 中）**

- 読む: 候補の関数の本体と、同じファイルの既存の小さい関数（命名・粒度の基準）
- 読む: agentflow の関数を選ぶ場合は `workflow/agentflow/AGENTS.md`「構成と依存の向き」と `runs.py` の出力形式に関するテスト（出力を変えない）

## 触るファイル

### 変更

- 選んだ関数のファイル（開始時に確定）
- findings・`progress/07-complexity.md`（新規）

## 決定事項・注意点／落とし穴

| 決定                                                                       | 理由                                                                                                                                                                                                                |
| -------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| agentflow 自身（`runs.py`・`loop.py`）を対象にするのは、他の対象の後にする | 直される側と直す側が同じだと、ワークフローの欠陥と変更の影響が混ざる（dogfood の task-ideas「避けるもの」）。dogfood.py の `--runner main`（Step 1）で、対象が agentflow でもメインのチェックアウトのコードで動かす |
| 出力・例外・戻り値を変えない。テストは変えない（足すのはよい）             | 純粋なリファクタに限る                                                                                                                                                                                              |
| 上位を順に取らず、テストの有無・触る予定・リポジトリの持ち主で選ぶ         | finding-refactor-targets の方針                                                                                                                                                                                     |

- 分割後に `just analyze --only lizard --only ruff` で認知的複雑度が下がったことを確かめる。下がらない（責務を動かしただけ）なら取り込まない。

## ルール更新ポイント

- なし

## 進め方

- **実行主体**: 選定と分割の設計はメインのエージェント（ユーザーと 1〜3 件ずつ確認。finding-refactor-targets の手順 3-1）。分割は agentflow。
- **TODO化**: 「候補の選定（ユーザー確認）」1 TODO、関数（または 2 関数の組）ごとに 1 TODO、「トリアージ」1 TODO。

## 前の STEP からの引継ぎ

- 新しい関数を作らせる目標文には「docstring 1 行」を書く。書かないと、どちらのモデルでも付いたり付かなかったりする（Step 5）。
- 作る関数のシグネチャ・呼び出し側に残すもの・変えないファイルまで書けば、1 組 = 1 タスクで途中の検証も落ちなかった（Step 5）。
- 実行数はパイロット以降 sonnet 10・terra 10（Step 3〜6）で同数。どちらから始めてもよい。
- 変更前後の出力を同じスクリプトで比べる（Step 6 は DB のダンプとツールの定義）と、テストに無い振る舞いも確かめられた。出力形式を持つ関数（`runs.py` など）で使う。
- 開始時の complexity は 920 件（Step 6 の後の `just analyze`）。

## 割り当て

| 実行         | リポジトリ | モデル | 関数                                              | 件数 |
| ------------ | ---------- | ------ | ------------------------------------------------- | ---: |
| cx-config    | tools      | terra  | `_command_config_show`・`_command_config_explain` |    7 |
| cx-manifest  | tools      | sonnet | `_validate_entry`・`validate_manifest`            |    6 |
| cx-show      | workflow   | sonnet | `cmd_show`                                        |    4 |
| cx-iteration | workflow   | terra  | `show_iteration`                                  |    4 |

## 実行中に判明した変更

- 6 関数の指摘 21 件をすべて解消した（complexity 920 → 899）。数値と検証は [progress/07-complexity.md](progress/07-complexity.md)。
- 候補はこのファイルの例から選び、ユーザーへの事前の確認は挟まずに進めた（「Step 7 を行ってコミット」という依頼だったため）。
- 同じリポジトリの実行は直列という共通手順を外し、触る場所が重ならない 2 本ずつを同じ base から並行で流した。合わせた後のコードで検査を流し直した。
- 変更前後の比較の検査に欠陥が 3 つ見つかった。作り方の注意は [99-wrap-up.md](99-wrap-up.md) の持ち越しに書いた。
