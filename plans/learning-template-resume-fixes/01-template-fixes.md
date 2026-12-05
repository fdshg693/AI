---
type: Plan Step
status: implementing-done
---

# Step1 — learning-template の再開まわりの弱点を直す

## やること

中間振り返りの弱点1〜3と弱点5を `templates/core/learning-template` で直す。

1. **現在地の正本を1か所にする（弱点2）** — `study/{topic}/PLAN.md` の冒頭に「現在地」節（到達点、次の一手、未決事項）を置き、ここを正本にする。テーマの `AGENTS.md` の「まだ触れていない主要概念」は PLAN の現在地へのリンクにし、同じ内容を書かない。`study/AGENTS.md` の到達点は1〜2行に保ち、次の一手を書かない。
2. **途中でも記録する（弱点3）** — 「ドキュメント管理」に規則を足す。調べ物や比較が1つ終わったら、その時点でプロジェクトの README に結果を書く。索引（各 AGENTS・PLAN の現在地）の更新は作業の最後でよい。会話が長くなって要約されると、書いていない内容は失われることも理由として書く。
3. **概念欄の膨張を防ぐ（弱点1）** — テーマの `AGENTS.md` の「学習済みの概念」は1概念1行にする。数値・出典・経緯はプロジェクトの README か KNOWLEDGE に置いてリンクする。この規則を雛形の記入欄と guides/03 に書く。
4. **学習以外の用途での読み替えを移植ガイドに足す（弱点1・5）** — `guides/04-adapting.md` に節を足す。戦略の検討などに使う場合は、「理解度」を「検討の到達点」に読み替える。「学習済みの概念」は「決めたこと（利用者の判断）」「分かったこと（出典付きの事実）」「AI の提案（未決定）」の3節に分ける。

## 読むべきファイル

**変える規則の現在の文面を確認するため（優先度: 高）**

- 読む: `templates/core/learning-template/AGENTS.md` — 編集時のルール（guides と references を対で更新する、lint の実行）
- 読む: `templates/core/learning-template/references/AGENTS.md` の「ドキュメント管理」
- 読む: `templates/core/learning-template/references/study/{topic}/AGENTS.md`、`PLAN.md`
- 読む: `templates/core/learning-template/guides/03-agent-instructions.md` の「トピック階層」

**直す根拠を確認するため（優先度: 中）**

- 読む: `experiments/cases/android-app-strategy/notes/review-2026-12-06.md`
- 読む: `experiments/cases/android-app-strategy/work/study/niche/AGENTS.md`、`PLAN.md` — 重複と膨張の実例

**影響範囲を確認するため（優先度: 中）**

- Grep: `まだ触れていない|学習済みの概念|作業の最後|理解度` を `templates/` で検索する — 文言を参照している箇所の漏れを防ぐ
- 読む: `templates/core/learning-template/lint_learning_repo.py` — 見出しや必須ファイルを検査しているか（`LAYOUT`、`PLACEHOLDER`）
- 読む: `templates/.claude/skills/template-review/SKILL.md` — テンプレートを変えるときの確認手順

## 触るファイル

- 変更: `templates/core/learning-template/references/AGENTS.md` — 「ドキュメント管理」に現在地の正本と途中で記録する規則を足す
- 変更: `templates/core/learning-template/references/study/AGENTS.md` — 到達点は1〜2行、次の一手は PLAN を見る、と書く
- 変更: `templates/core/learning-template/references/study/{topic}/AGENTS.md` — 概念欄の書き方、「まだ触れていない」を PLAN へのリンクに
- 変更: `templates/core/learning-template/references/study/{topic}/PLAN.md` — 冒頭に「現在地」節
- 変更: `templates/core/learning-template/guides/03-agent-instructions.md` — トピック階層の3点の説明を合わせる
- 変更: `templates/core/learning-template/guides/04-adapting.md` — 学習以外の用途での読み替えの節、対応表の「理解度」の説明

## 決定事項

| 決定                                                                                           | 理由                                                                                         |
| ---------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| 現在地の正本はテーマ AGENTS ではなく PLAN に置く                                               | PLAN はすでに「ロードマップの正本」。古いケースでは再開の起点が毎回 PLAN だった              |
| 新しいファイル（引き継ぎメモ、意思決定ログ）は足さない                                         | ファイルが増えると、重複記載がさらに増える。既存ファイルの役割を絞るほうが弱点2に効く        |
| 「決めたこと／分かったこと／AI の提案」の3分割は references に入れず、移植ガイドの例にとどめる | 学習の用途では「学んだ概念」1つで足りる。用途を広げるかどうかは2つ目のケースを見てから決める |
| 弱点4（プロジェクトの区切り方）は直さない                                                      | 1回しか起きておらず、利用者の選択によるもの                                                  |

## 注意点・落とし穴

- `references/` にドメイン固有の文言を入れない。記入欄は `（…）` で書く。
- 見出しを変えると、lint や他の guides がその見出しに依存していないかを確かめる必要がある。
- `templates` はサブモジュール。中でコミットしてから、アンブレラでポインタを更新する。作業前に detached HEAD でないことを確かめる。
- 検査: `uv run lint_learning_repo.py --allow-placeholders references` と `uv run lint_learning_repo.py --allow-placeholders .`（`templates/core/learning-template` で実行）がエラー0で終わること。

## ルール更新ポイント

- 規則の本文は `references/AGENTS.md` と各雛形にある（このステップそのもの）。テンプレートの編集規約（`learning-template/AGENTS.md`）は変えない。

## 進め方

- **実行主体**: メインのエージェントが単独で行う。文言の調整が中心で、委任すると方針の伝達コストのほうが高い。
- **TODO化**: やることの1〜4を各1項目にし、lint を通したら1コミットにまとめる。

## 実行中に判明した変更

- テーマ `AGENTS.md` の「まだ触れていない主要概念」は、リンクだけを置く「次に触れる概念」節に変えた。あわせて見出しを「ユーザーのレベル感と現状まとめ」にした。
- guides/03 は「最初は AGENTS 1枚、長くなったら3分割」から「最初から AGENTS と PLAN の2枚、長くなったら HISTORY を足す」に書き換えた。PLAN の「現在地」を正本にするため。
- `uv run lint_learning_repo.py --allow-placeholders .` は `README.md:9` の `../README.md#一覧`（チェック対象外へのリンク）で1件エラーになる。今回触っていない `README.md` の既存の問題で、`references` 側はエラー0。
