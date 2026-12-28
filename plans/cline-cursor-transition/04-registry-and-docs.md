---
type: Plan Step
---

# Step 4: アンブレラの `registry/` と文書を合わせる

> [03-decide-and-split.md](03-decide-and-split.md) の決定に従う。`grok` は対応するツールとして足さない。

## やること

`cursor` の説明を「Grok Build（旧 Cursor）の Agents Window と旧 CLI」に直す。`grok` でこのリポジトリを開いたときの動きを、フックの文書に書く。Step 1 で移した README への参照の残りも直す。

着手の条件: 概要の表にあるサブモジュールのプラン 2 つが、どちらも終わっていること。

## 読むべきファイル・実行推奨Grep

**直す所を探すため（優先度: 高）**

- 読む: `registry/ai-tools.yaml` の `cursor`、`maintenance/docs/ai-tools-config.md`
- Grep: `[Cc]ursor`（`maintenance/docs/`・`maintenance/plugin/`・`docs/`・`README_EN.md`）
- Grep: `\.cursor/rules`（`agent-compat/docs/`・`tools/coding-agent/agents-rules/`）

## 触るファイル

### 変更（アンブレラ）

- `registry/ai-tools.yaml` — `cursor` の説明
- `registry/models.yaml` — `composer-2.5`・`grok-4.7-medium` の `exception` の言い方（旧プランの自社モデルの枠）。採用と ID は変えない
- `maintenance/docs/hook-distribution.md`・`maintenance/docs/model-selection.md`・`README_EN.md`

### 変更（サブモジュール。それぞれの中でコミットする）

- `agent-compat/docs/differences/cursor.md` — 旧 CLI の後継の `grok` は対象外であること、`.cursor/rules/` の `.md` は `grok` なら読むこと
- `tools/coding-agent/agents-rules/agents_rules/targets.py` — コメントの `.cursor/rules/README.md` を `.cursor/README.md` に

## 決定事項・注意点／落とし穴

| 決定                                           | 理由                                                         |
| ---------------------------------------------- | ------------------------------------------------------------ |
| `registry/ai-tools.yaml` に `grok` を足さない  | Step 3 の決定。足すと、生成・gitignore・端末の設定まで広がる |
| Cursor の complex は `gpt-6.2-sol-high` のまま | 旧プランを続けるので、他社モデルの枠が使える                 |

- `registry/models.yaml` は [clinepass-end.md](../clinepass-end.md) も変える。同じ日に行うなら、先に終えた方をコミットしてから始める。
- X のサブスクリプションに切り替えたときは、Cursor のモデルの選び方をやり直す（他社モデルが枠の外の従量になる）。`model-selection.md` の例外の節に 1 行書いておく。

## 計画との差分

- `agent-compat` の `hooks/REFERENCES.md` も直した。`cursor.com/docs/hooks.md` を案内していた（`skills/` のプランで見つけた）。
- `maintenance/docs/ai-tools-config.md` は、ツール名の列挙だけなので変えなかった。

## ルール更新ポイント

- `maintenance/docs/hook-distribution.md`: `grok` は Claude Code 用のフックを読むが、成果物の判定で何もせずに終わること。保護のフックも効かないこと。`grok-hook-guard` で実機の確認ができていなければ、「`grok` 2.0.25 の文書に基づく。実機では未確認」と添える
- `maintenance/docs/model-selection.md`: 契約を替えたときに見直す点

## 作業単位

- [x] サブモジュールの 2 ファイル
- [x] `registry/` と `maintenance/docs/`、`README_EN.md`、サブモジュールのポインタ

## 進め方

- **実行主体**: メインエージェント。
