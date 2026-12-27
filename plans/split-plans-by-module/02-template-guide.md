---
type: Plan Step
---

# Step 2: テンプレートに複数リポジトリでの置き場所の指針を足す

## やること

- テンプレート `plans` に、複数のリポジトリやモジュールで作業するときの指針を足す。内容は、プランは変更の中心になるリポジトリに置く、またがる作業はまず分ける、調整が要るときだけ親に薄いプランを置く、リポジトリをまたぐ `depends_on` は書かない、の 4 点。
- 新しい版を、このリポジトリの `plans/` に取り込む。

## 読むべきファイル・実行推奨Grep

**書く場所と版の上げ方を決めるため（優先度: 高）**

- 読む: `templates/core/plans/guides/plan-writing.md` — 「ステップ分割の目安」「プランフォルダ間の依存関係」
- 読む: `templates/core/VERSIONING.md`、`templates/core/AGENTS.md`
- 読む: `tools/skill-tools/docs/templates.md` — `templates update` の動き

## 触るファイル

- 変更: `templates/core/plans/guides/plan-writing.md` — 置き場所の節
- 変更: `templates/core/plans/AGENTS.md` — 不変条件に 1 行とリンク
- 変更: `templates/core/plans/template.toml`・`CHANGELOG.md`
- 変更: `plans/`（配布された同じファイル）・`skill-tools.templates.lock` — `skill-tools templates update plans` の結果

## 決定事項・注意点／落とし穴

| 決定                                                                                                               | 理由                                                                                        |
| ------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------- |
| minor（2.2.0）を上げる                                                                                             | 導入先の作業なしで使える指針の追加のため                                                    |
| テンプレートには一般的な原則だけを書く。ルールを 1 か所に置いて参照する方法・ポインタ更新・`just plans` は書かない | サブモジュール構成のこのリポジトリに固有の運用のため（Step 3 で「導入先固有の運用」に書く） |
| 1 つのリポジトリだけの導入先では読み飛ばせる書き方にする                                                           | ほとんどの導入先には関係が無いため                                                          |

- `plans/` の配布ファイルを直接編集しない。必ず `templates/core/plans` を直してから更新する。

## ルール更新ポイント

- `templates/core/plans/AGENTS.md` と `guides/plan-writing.md`（このステップの成果物そのもの）。

## 作業単位

- [x] テンプレートの改訂と版の更新（`templates` でコミット）
- [x] `plans/` への取り込みとポインタの更新（アンブレラでコミット）

## 進め方

- **実行主体**: メインエージェント。
