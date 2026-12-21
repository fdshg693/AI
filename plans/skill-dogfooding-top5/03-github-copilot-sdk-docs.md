---
type: Plan Step
status: ready
---

# Step 3: github-copilot-sdk-docs の周回

## やること

`skills/plugins/ai-tools-knowledge/skills/github-copilot-sdk-docs/SKILL.md`（GitHub Copilot SDK について docs.github.com の URL へ案内する参照型スキル）を [skill-dogfooding](../../maintenance/plugin/skills/skill-dogfooding/SKILL.md) の 2〜5 節で 1 周する。

シナリオ案:

1. スキル名なし: 「`@github/copilot-sdk` で、自前のツールを持つエージェントを Python から動かしたい。認証方式の選び方と最小コードの流れを教えて」
2. 取り出せるか: 「Copilot SDK のセッションを永続化して別プロセスから再開する方法と、そのときの制限は？」（本文の URL 一覧から該当ページにたどり着けるか）

## 読むべきファイル・実行推奨Grep

**シナリオを作るため（優先度: 高）**

- 読む: 対象 `SKILL.md`（78 行）— URL 一覧と、各リンクに付けた要約

**リンク切れ・古さを確かめるため（優先度: 高）**

- 本文の docs.github.com の URL を全部取り出し、現行版で開けるか・要約が合っているかを確かめる（`web-lookup` スキルのページ取得を使う）。隔離セッションに任せず、メインで行う
- 実行: `git -C skills log --oneline -- plugins/ai-tools-knowledge/skills/github-copilot-docs plugins/ai-tools-knowledge/skills/github-copilot-observability-docs`

## 触るファイル

### 変更（`needs-fix` のときだけ）

- `skills/plugins/ai-tools-knowledge/skills/github-copilot-sdk-docs/SKILL.md` — URL・要約の修正と `meta.version` のバンプ（1.0.2 → 1.0.3）
- `maintenance/skill-risk/dogfood.yaml` — 必ず

## 決定事項・注意点／落とし穴

| 決定                                                                                       | 理由                                                                |
| ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------- |
| `--plugin-dir skills/plugins/ai-tools-knowledge`、`--expect-skill github-copilot-sdk-docs` | 最初の `.claude-plugin/plugin.json`                                 |
| 許可は既定（`WebFetch` を含む）のまま                                                      | スキルは URL を WebFetch させる作りで、それ以外のコマンドを持たない |
| URL の現行確認はシナリオとは別にメインで行う                                               | 隔離セッションは本文の要約を信じて答え、古さを報告しない            |

- 同じプラグインの `github-copilot-docs` が先に起動することがある。SDK の質問で SDK 専用スキルが選ばれるかを見る。
- Step 4 と依存先 `github-copilot-docs` を共有する。`upstream-docs-sync`（対象 id `github-copilot-docs`）でスナップショットを取り直すなら、Step 3 で 1 回だけ行い Step 4 はそれを使う。スナップショットは gitignore なのでコミットは無い。比べる前に `github-copilot-docs/output/` の取得日時を確かめる。`github-copilot-observability-docs` は upstream-docs-sync の対象外なので、必要なら現行ページを直接見る。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メインのエージェント。URL の現行確認は `web-lookup` スキルのページ取得で行う（判断はメイン）。
- **TODO化**: 本文 URL の現行確認 + 概要「進め方」の共通 TODO。
