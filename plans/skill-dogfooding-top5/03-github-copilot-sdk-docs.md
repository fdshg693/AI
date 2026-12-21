---
type: Plan Step
status: implementing-done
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

## 実行中に判明した変更

- 判定 `needs-fix` → `fixed`（`skills@dbde4f6`、1.0.3）。シナリオ 2 件とも自動起動した。本文の URL 34 件はすべて現行で開けたが、現行の索引（`/api/pagelist`）にある `auth/server-to-server-tokens`・`setup/in-process-runtime`・`features/changing-tools`・`features/client-info`・`features/customization-locations` が一覧に無く、シナリオ 1 の認証方式の選び方に server-to-server が出なかった。Bundled CLI の注記に Python（`python -m copilot download-runtime`）が無く、シナリオ 1 が Python で CLI が要るかを迷った。修正後にシナリオ 1 を再実行して両方の解消を確認した（残る「CLI 同梱」と「CLI 導入が前提」の併存は公式ドキュメント側の記述）。
- `hooks/`・`troubleshooting/` の子ページは本文が案内する索引ページから辿れるので足していない。
- `github-copilot-docs/output/llms.txt`（2026-12-17 取得）には copilot-sdk の項目が無く（本文の注記どおり）、比較に使えないため `upstream-docs-sync` は走らせていない。Step 4 で使うなら取得日時を見て判断する。
- 隔離セッションの `curl` が拒否されたのは既定の許可によるもので、スキルの不具合ではない（web-fetch で代用した）。
- 対象外の古い記述は見つからなかった。
