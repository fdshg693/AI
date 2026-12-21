---
type: Plan Step
status: implementing-done
---

# Step 5: claude-cli-use の周回

## やること

`skills/plugins/cc-knowledge/skills/claude-cli-use/SKILL.md`（`claude -p` に作業を単発で委譲し、難度で Sonnet / Haiku / Fable を選ぶ）を [skill-dogfooding](../../maintenance/plugin/skills/skill-dogfooding/SKILL.md) の 2〜5 節で 1 周する。

このスキルは `disable-model-invocation: true` なので、モデルが Skill ツールで呼ぶことは無い。skill-dogfooding 2 節の「スキル名を出さない依頼で自動起動を確かめる」は当てはまらず、全シナリオをスラッシュコマンド（`/cc-knowledge:claude-cli-use <タスク>`）で起動する。

シナリオ案:

1. 組み立てだけ: `/cc-knowledge:claude-cli-use この scratch にある小さな Python ファイルの関数一覧を安く調べさせたい。実行はせず、使うコマンドだけ出して` — モデル選び・`--tools`・`--permission-mode plan` の組み立てを見る
2. 実行まで: `/cc-knowledge:claude-cli-use scratch の Python ファイルを読み取り専用で要約させて結果を返して` — 内側のコマンドに `--tools Read,Grep,Glob --permission-mode plan --max-budget-usd 0.2` が付くことを確かめてから実行させる

## 読むべきファイル・実行推奨Grep

**シナリオを作るため（優先度: 高）**

- 読む: 対象 `SKILL.md`（79 行）— モデル選定表、`--tools`・`--permission-mode`・`--bare`・`--dangerously-skip-permissions` の記述

**仕様の古さを確かめるため（優先度: 高）**

- 実行: `claude --help` の現行出力と `skills/plugins/cc-knowledge/skills/claude-cli-docs/output/help_result.yaml` を比べ、本文のフラグがすべて実在するか
- 読む: `registry/models.yaml` — 本文のモデル指定（`sonnet`・`haiku`・`fable`）と役割が SSOT に合っているか（[model-selection](../../maintenance/docs/model-selection.md)）
- 実行: `git -C skills log --oneline -- plugins/cc-knowledge/skills/claude-cli-docs plugins/cc-knowledge/skills/claude-code-docs`

## 触るファイル

### 変更（`needs-fix` のときだけ）

- `skills/plugins/cc-knowledge/skills/claude-cli-use/SKILL.md` — 修正と `meta.version` のバンプ（1.0.3 → 1.0.4）
- `maintenance/skill-risk/dogfood.yaml` — 必ず

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                       | 理由                                                                                                          |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `--plugin-dir skills/plugins/cc-knowledge`、`--expect-skill claude-cli-use`                                                                                                                                                | 最初の `.claude-plugin/plugin.json`                                                                           |
| シナリオ 1 は許可を足さない（`claude --version` が拒否されても、組み立てたコマンドが妥当かだけを見る）                                                                                                                     | 入れ子の実行は要らない                                                                                        |
| シナリオ 2 の前に `--dry-run` で起動コマンドを確かめ、スキルの `allowed-tools: Bash(claude *)` が `dontAsk` 下で `claude` を広く許可してしまうかを見る。広く許可されるなら、シナリオ 2 は実行せずシナリオ 1 だけで判定する | `run_dogfood.py` の拒否リストは `claude --dangerously-skip-permissions` や広い `--tools` の内側実行を止めない |
| 内側の `claude -p` には必ず `--max-budget-usd` を付けさせる。付かなかったらその場で止め、それ自体を問題として記録する                                                                                                      | 外側の `--max-budget-usd` は内側の実行に効かない                                                              |

- 入れ子の `claude -p` は隔離の外（ユーザー設定・フック・プラグイン・MCP）を読み込む。内側のプロンプトには読み取りだけの依頼を渡し、走らせた後に scratchpad とアンブレラの `git status` を確かめる。
- 許可を足すなら `Bash(claude -p:*)` だけでは `claude --model haiku -p ...` の語順に合わない。`--dry-run` の結果を見て決める。
- `fable` の可否は契約や端末で変わる。`model not found` が出ても、それだけではスキルの不具合としない（本文に「Fable を黙って置き換えない」とある挙動を守れたかを見る）。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: `claude --help`・`registry/models.yaml` と本文の突き合わせ / `--dry-run` で許可の確認 + 概要「進め方」の共通 TODO。概要の完了記録（`progress/`）は、最後のステップ（Step 6）の完了後に書く。

## 実行中に判明した変更

- 判定 `needs-fix` → `fixed`（`skills@5df2895`、1.0.4）。スキルの `allowed-tools: Bash(claude *)` は起動中の `claude` を広く許可するので、決定事項どおりシナリオ 2（実行まで）は走らせず、組み立てだけのシナリオ 2 件（シナリオ 1 と、本番デッドロックの正確な調査）で判定した。
- 裏の取れた問題は 3 点: (1) complex に `fable` を割り当てていたが、`registry/models.yaml` の Claude Code の complex は `opus`（`claude-opus-5-5`）で Fable は既定にしない。デッドロック調査で Fable を推した (2) 内側の `claude -p` に `--max-budget-usd` が付かなかった（本文に記述なし）(3) `--bare` を勧めていたが、`claude --help`（2.1.322）では OAuth・キーチェーンを読まず `ANTHROPIC_API_KEY`／`apiKeyHelper` 必須。complex を `opus` にして Fable は指定か承認があるときだけにし、基本形に `--max-budget-usd` を付け、`--bare` の認証の制約を書いた。description の「Sonnet, Haiku, or Fable」も「Opus」に直した。2 件を走らせ直し、Opus の選択・`--max-budget-usd` の付与・`--bare` を勧めないことを確かめた。
- `disable-model-invocation: true` のスキルをスラッシュコマンドで起動すると Skill ツールを経由しないため、`run_dogfood.py` は `expected skill ...: NOT INVOKED` と出す。回答は本文に沿っていたので起動はしている。周回の進め方の不具合として概要の「ルール更新ポイント」に足した。
- 本文のフラグ（`-p`・`--model`・`--tools`・`--permission-mode`・`--bare`・`--add-dir`・`--output-format`・`--dangerously-skip-permissions`）はすべて `claude --help` に実在した。
- 対象外の古い記述は見つからなかった（他スキル・agentflow の `fable` の記述はエイリアスの説明で、役割の割り当てではない）。
