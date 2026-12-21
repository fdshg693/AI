---
type: Plan Step
status: implementing-done
---

# Step 1: antigravity-memory の周回

## やること

`skills/plugins/ai-tools-knowledge/skills/antigravity-memory/SKILL.md`（GEMINI.md・AGENTS.md・`.agents/rules`・Workflows の置き場所と書き方）を [skill-dogfooding](../../maintenance/plugin/skills/skill-dogfooding/SKILL.md) の 2〜5 節で 1 周する。

シナリオ案:

1. スキル名なし: 「Antigravity でプロジェクト全体に効くコーディング規約を置きたい。GEMINI.md と AGENTS.md とワークスペース Rules のどれに書くべきか」
2. 中心の手順: 「サブディレクトリごとに違うルールを Antigravity に読ませたい。公式に書かれていることと書かれていないことを分けて、置き場所の案を出して」（本文の「ネストと再読込のタイミングは公式に記載があるか」の扱いを試す）

## 読むべきファイル・実行推奨Grep

**シナリオを作るため（優先度: 高）**

- 読む: 対象 `SKILL.md` 全体（154 行）— 公式 URL と「公式に書かれていない」と断っている箇所を控える
- 読む: `.agents/README.md` — このリポジトリでの `.agents/rules/` の扱い（`agents-rules` CLI で生成。この端末では未生成）とスキルの説明が食い違っていないか

**依存先の変化を確かめるため（優先度: 中）**

- 実行: `git -C skills log --oneline -- plugins/ai-tools-knowledge/skills/antigravity-docs plugins/ai-tools-knowledge/skills/antigravity-skills` — 依存先がいつ・何を変えたか（ランキングの「deps changed」の中身）
- 準備: `antigravity-docs/output/llms.txt` はこの端末に無い（gitignore）。シナリオを走らせる前に `skills/plugins/ai-tools-knowledge/skills/antigravity-docs/download_antigravity_reference.py` で作る（または `upstream-docs-sync` の `antigravity-docs` 対象の初回実行）。無いまま走らせると、隔離セッションが antigravity-docs に頼ったとき `tool errors` になり、端末の状態とスキルの不具合を取り違える
- Grep: 作った `llms.txt` で `GEMINI.md`・`rules`・`workflows` — スナップショットと本文の差分の当たり

## 触るファイル

### 変更（`needs-fix` のときだけ）

- `skills/plugins/ai-tools-knowledge/skills/antigravity-memory/SKILL.md` — 裏の取れた問題の修正と `meta.version` のバンプ（1.1.0 → 1.1.1）
- `maintenance/skill-risk/dogfood.yaml` — `maintenance/plugin/skills/skill-dogfooding/scripts/record_dogfood.py` で書く（判定に関係なく必ず）

## 決定事項・注意点／落とし穴

| 決定                                                                                  | 理由                                                                                                        |
| ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `--plugin-dir skills/plugins/ai-tools-knowledge`、`--expect-skill antigravity-memory` | `SKILL.md` から上にたどって最初の `.claude-plugin/plugin.json`                                              |
| 許可は既定（読み取り系 + `WebFetch`）のまま                                           | スキルは動的コンテキストもコマンド実行も持たない参照型                                                      |
| 公式ドキュメントの現行版との差分を、シナリオとは別に取る                              | スナップショットを正として答えるスキルは、隔離セッションが古さを自分から報告しない（skill-dogfooding 2 節） |

- 同じプラグインに `antigravity-skills`・`antigravity-docs` があり、シナリオ 1 で別スキルが起動することがある。description の「Not for ...」の切り分けが効いているかもあわせて見る。起動しなかったのが description のせいか、依頼が別スキル寄りだったせいかは、スキル名を出した依頼で切り分ける。

## ルール更新ポイント

- なし（書き方の規則は writing-skill が正本）。

## 進め方

- **実行主体**: メインのエージェント。`run_dogfood.py` が隔離 `claude -p` を起動するので、Agent ツールのサブエージェントには委任しない。
- **TODO化**: antigravity-docs のスナップショット作成 + 概要「進め方」の共通 TODO。

## 実行中に判明した変更

- 判定 `needs-fix` → `fixed`（`skills@bb44328`、1.1.1）。シナリオ 2 件とも自動起動したが、公式の現行版（`docs/rules`・`docs/customization-discovery`）と食い違っていた。ネストと再読込は「未文書」とされていたが現行版には記載がある。ほかにグローバルの `AGENTS.md`、上限 24 KB + 20k tokens、Workflows の非推奨も現行版と合わず、出典の `docs/rules-workflows`・`docs/ide/rules` は 404 だった。修正後にシナリオ 2 を再実行して解消を確認した。
- 隔離セッションが公式の再取得に `curl` を使い、`dontAsk` で拒否された（`WebFetch` は許可済み）。スキルの不具合ではないので直していない。
- このスキルの範囲外だが、同じ古い記述が `agent-compat/docs/differences/antigravity.md`（12,000 文字・ネスト未文書）と `.agents/README.md`（frontmatter キーは公式未記載）に残っている。[Step 6](06-downstream-stale-docs.md) の対象一覧に載せた。
