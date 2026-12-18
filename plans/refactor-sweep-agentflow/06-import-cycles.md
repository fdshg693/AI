---
type: Plan Step
status: implementing-done
---

# Step 6: mcps/memo の import 循環を解く

## やること

- カテゴリ `dependency`（grimp import-cycle 13 件。すべて `mcps/memo`。例: `memo.infra.database → memo.migrations → … → memo.infra.database`）を解く。
- 循環の根（どのモジュールがどちらに依存すべきか）はメインのエージェントが決め、移す関数・変える import の表を目標文に書く。agentflow 1 実行（Codex と Claude のうち、それまでの実行数が少ないほう）。

## 割り当て（実績。開始時は 13 件）

| 実行（slug） | `--repo` | 対象                                                               | 件数 / タスク | モデル |
| ------------ | -------- | ------------------------------------------------------------------ | ------------: | ------ |
| cycles-memo  | mcps     | `infra.database` ↔ `migrations`（6）、`mcp.app` ↔ `mcp.tools`（7） |        13 / 2 | sonnet |

## 読むべきファイル・実行推奨Grep

**循環の構造を確かめるため（優先度: 高）**

- 読む: `report.json` の `dependency` の 13 件の `message`（循環の経路）
- 読む: `mcps/memo/src/memo/infra/database.py`・`mcps/memo/src/memo/migrations/`（`runner.py`・`m001_foreign_keys.py` など） — 循環の中心
- codegraph: `memo.infra.database` と `memo.migrations` の間の呼び出し関係
- 読む: `mcps/memo/src/memo/AGENTS.md` — 層の約束（infra・migrations の向き）

## 触るファイル

### 変更

- `mcps/memo/src/memo/infra/database.py`、`mcps/memo/src/memo/migrations/*` ほか循環の経路にあるモジュール（開始時に確定）
- `mcps/memo/src/memo/AGENTS.md`（依存の向きを変えた場合）
- findings・`progress/06-import-cycles.md`（新規）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                       | 理由                                                         |
| -------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| 関数内の遅延 import で循環を隠す直し方はしない（既に関数内 import で回避しているなら、それを依存の向きの修正に置き換える） | 指摘を消すだけの直し方になる。grimp も関数内 import を数える |
| 循環が 1 つの根（database と migrations の相互依存）に由来するなら、まとめて 1 実行で直す                                  | 13 件は同じ経路の派生である可能性が高い（開始時に確かめる）  |

- マイグレーションの実行順・DB スキーマに影響しないこと。テスト（`mcps/memo/tests`）を `python-package` プリセットで流す。

## ルール更新ポイント

- `mcps/memo/src/memo/AGENTS.md`: infra と migrations の依存の向きを 1 行足す（解き方で向きが変わった場合）

## 進め方

- **実行主体**: 設計はメインのエージェント、書き換えは agentflow 1 実行。
- **TODO化**: 「循環の分析と設計」「実行・取り込み」「トリアージ」の 3 項目。

## 前の STEP からの引継ぎ

- 新しい関数を作らせる目標文には「docstring 1 行」を書く。書かないと、どちらのモデルでも付いたり付かなかったりする（Step 5）。
- 作る関数のシグネチャ・呼び出し側に残すもの・変えないファイルまで書けば、1 組 = 1 タスクで途中の検証も落ちなかった（Step 5）。
- 実行数は、パイロット以降 sonnet 9・terra 10（Step 3〜5）。sonnet が少ない。1 組だけなら agentflow を使わず直接直すほうが早い。

## 実行中に判明した変更

- 13 件は 1 つの根ではなく 2 つの根だった。`mcp.app` ↔ `mcp.tools` は、`mcp` インスタンスを新規 `server/mcp/instance.py` に分けて `app → tools → instance` にした。
- `init_db()` は `infra/database.py` から新規 `migrations/bootstrap.py` に移し、`migrations → infra` の一方向にした。`memo.infra.database.init_db` は残していない（使うのはパッケージ内とテストの準備だけ）。
- `mcps/memo/docs/FOLDER_STRUCTURE.md`・`SCHEMA.md` と各層の `AGENTS.md` も直した。結果と検証は [progress/06-import-cycles.md](progress/06-import-cycles.md)。
