---
type: Plan Step
status: implementing-done
---

# Step5: 使い方スキル（作り方と読み方）と登録・ドキュメント

> [04-batch-and-edit.md](04-batch-and-edit.md) の続き。

## やること

- AI が資料・スライド用の画像を作るときの手順を教えるスキル `imagegen-cli` を `tools/_plugin/my-tools/skills/` に作る。内容は大きく 2 つ。
  - **作り方**: レイアウトに合わせたサイズ・アスペクト比の選び方、プロンプトの書き方（画風の揃え方、画像内に文字を描かせない、余白を残す）、透過背景のアイコン、1 デッキ分は `batch` で作る、`--dry-run` と `--max-cost`、HTML への載せ方（相対パス・`width`/`height`・`alt`）
  - **読み方**: 元画像は Read しない（Read は失敗せずに上限近いトークンを黙って消費する）。標準出力の JSON とサイドカーで結果を判断し、見た目の確認が必要なときは縮小版だけを読む。複数枚の品質確認や細部の確認は新規のサブエージェント（fork ではない。fork は親の画像を引き継ぐ）に任せ、言葉の評価だけを返させる。読む前に推定トークンと `read_warnings` を見る。1 セッションで読む画像の枚数を抑える（会話内の画像が 20 枚を超えると長辺 3,000 px 超の画像が拒否される）。既存の画像は `imagegen inspect` で確認してから読む
- `imagegen` を `registry/repo-tools.yaml` に登録し、`tools/README.md`・`docs/integrations/cli-tools.md`・`maintenance/docs/tools-directory-layout.md` に載せる。

## 読むべきファイル・実行推奨Grep

**付属スキルの規約を確認するため（優先度: 高）**

- 読む: `maintenance/docs/tool-companion-skills.md` — 置き場所、セットアップを扱わない責務の境界、frontmatter の `meta`
- 読む: `tools/_plugin/my-tools/skills/azspeech-cli/SKILL.md`・`dialogue.md`・`README.md` — `--ai-help` の埋め込みと、目的別に本文を分ける形の直近の前例
- 読む: `registry/meta_field.yaml` — `meta:` の各フィールドの意味

**登録と生成物を確認するため（優先度: 中）**

- 読む: `maintenance/docs/repo-tools-config.md` — `repo-tools.yaml` の項目と検査
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`・`maintenance/plugin/skills/committing/SKILL.md` — lefthook が再生成するものと 2 段階コミット
- Grep: `azspeech` in `docs/integrations/cli-tools.md`・`docs/integrations/justfile` — CLI の導入手順の載せ方

## 触るファイル

### 新規

- `tools/_plugin/my-tools/skills/imagegen-cli/SKILL.md` — 入口。前提条件、`imagegen --ai-help` の埋め込み、作り方と読み方の要点（読み方の規則は入口に必ず置く）
- `tools/_plugin/my-tools/skills/imagegen-cli/prompting.md` — 資料・スライド向けのプロンプトの書き方、画風を揃える `style` の例
- `tools/_plugin/my-tools/skills/imagegen-cli/reading-images.md` — 画像の読み方の詳細（縮小版・サブエージェントへの依頼文の型・トークンの目安の表）
- `tools/_plugin/my-tools/skills/imagegen-cli/README.md` — メンテナ向けの設計意図

### 変更

- `registry/repo-tools.yaml` — `imagegen` を追加（`path: tools/llm/imagegen`、`install: uv tool install --editable tools/llm/imagegen`、`description: tools/llm/imagegen/pyproject.toml#project.description`）
- `tools/README.md` — `llm/` に追加
- `maintenance/docs/tools-directory-layout.md` — `llm/` の例に追加
- `docs/integrations/cli-tools.md` — 導入手順と、frontmatter の `description` のツール名の列挙
- `docs/integrations/justfile` — `*-local` と `*-git` のレシピを対で追加
- lefthook が再生成するファイル（`tools/_plugin/my-tools/skills/CATALOG.md`、ルート直下の生成コピーなど）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                    | 理由                                                                                                                |
| --------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| スキルは `tools/_plugin/my-tools/skills/` に置く                                                                                        | 本文が `imagegen` のインストールを必須にしているので、`repo-layout.md` の判定基準で tools 付属スキル                |
| 読み方の規則は `reading-images.md` に分けつつ、要点（元画像を読まない・縮小版を読む・確認はサブエージェント）は `SKILL.md` の本文に置く | 分けた本文は読まれないことがある。トークン浪費を防ぐ規則は入口で必ず目に入るようにする                              |
| サブエージェントに確認を任せるときの依頼文の型（何を確認するか・返す形式・元画像を読んでよい条件）をスキルに載せる                      | 依頼が曖昧だとサブエージェントが「画像を説明する」だけで終わり、修正の判断材料にならない                            |
| スキルはセットアップをしない。前提が無ければ `tools/llm/imagegen/README.md` へ案内する                                                  | `tool-companion-skills.md` の責務の境界                                                                             |
| フラグの表はスキルに転記せず、`imagegen --ai-help` を正本にする                                                                         | CLI の変更でスキルが古くならないようにする（`azspeech-cli`・`aim-cli` と同じ）                                      |
| スキル本文にスキル外のパスを書かない（README は可）                                                                                     | このリポジトリのスキルの規約。配布先でパスが解決できない                                                            |
| `release: true` にするかはユーザーに確認する                                                                                            | true にすると tools-site とリリース workflow に載る                                                                 |
| アンブレラの `registry/repo-tools.yaml` への登録を先にファイルへ書いてから、`tools/` の中でスキルをコミットする                         | pre-commit がスキルの `requires_repo_tools` をアンブレラの登録と照合する可能性がある（`azspeech` のときと同じ順序） |

- スキルの `meta` には `requires_repo_tools: imagegen`、`requires_install: uv tool install --editable tools/llm/imagegen`、`requires_env: OPENAI_API_KEY, GEMINI_API_KEY`（どちらか一方でよいことは本文に書く）、`dependencies`（`httpx`・`Pillow`）を書く。
- 作り方の本文には、プロバイダの使い分け（透過・寸法の自由指定・圧縮率が要るなら OpenAI、参照画像を多く使う一貫性や安い 1K 量産なら Gemini。Gemini の出力には SynthID 透かしが入る）を書く。
- 生成物の再生成は lefthook に任せ、同じ検査コマンドを手で先に叩かない（`changing-skills-and-tools` スキルの手順）。

## ルール更新ポイント

- `tools/README.md`（変更）: 索引に 1 行
- `maintenance/docs/tools-directory-layout.md`（変更）: `llm/` の例の列挙
- `tools/_plugin/my-tools/skills/imagegen-cli/README.md`（新規）: スキルの設計意図と、トークン規則・プロバイダ・CLI のオプションを変えたときに見直す箇所

## 進め方

- **実行主体**: メインエージェント。スキルを書いたら、別のサブエージェントに「このスキルだけを読んで、3 枚のスライドの HTML に挿絵を付ける」を試してもらい、元画像を読まずに済んだか・迷った箇所を確認して直す。
- **TODO化**: (1) `registry/repo-tools.yaml` への登録をファイルに書く、(2) スキルの作成と試用、`tools/` でコミット、(3) 索引とドキュメント、アンブレラでコミット、の 3 項目。

## 実行中に判明した変更

- 2026-11-24（Step1 完了時）: 読み方の規則に Claude Code の実際の挙動（Read は縮小して黙って消費する・fork は画像を引き継ぐ・20 枚超の 3,000 px 規則）を反映。`requires_env` とプロバイダの使い分けを確定。
- 2026-11-24（実装完了）: 次のとおり実装した。
  - `registry/repo-tools.yaml` に `imagegen` を `release: true`（ユーザー確認済み）で登録した。`tools/README.md`・`maintenance/docs/tools-directory-layout.md`・`docs/integrations/cli-tools.md`（節 7、リリース対象の表、件数）・`docs/integrations/justfile`（`imagegen-local`／`imagegen-git`。`subdirectory=llm/imagegen`）に載せた。
  - スキル `imagegen-cli` は `SKILL.md`・`reading-images.md`・`prompting.md`・`README.md` の 4 ファイル。`prompting.md` の寸法の表と `batch` の見本は `generate --dry-run`・`batch --dry-run` で確かめた。
  - 試用: 新規のサブエージェントにスキルだけを読ませ、Step4 の実機確認で作った画像（`temp/imagegen-skill-trial/` に複製）で 3 枚のスライドを作らせた（課金なし）。元画像は読まず、確認は新規のサブエージェントに任せた。指摘を受けて、自分で読む枚数（1〜2 枚）、既存の画像を縮小する基準（長辺 768 px 超。1,500 トークンの基準は規則 1 と食い違うので廃止）、`style_ref` を使う画像に構図を変える指示を必ず書くこと、`style` は画像ごとに外せないので透過のアイコンは仕様の外で作ること、正方形の縮小版のトークン、`inspect *.jpg` が縮小版を拾うことを足した。
  - CLI 側の課題として残したもの（未対応）: (1) `batch` の `skipped` の行は `preview` をサイドカーから写すので、画像のフォルダを移すと古い場所の縮小版を指す。`path` から求め直すのがよい。(2) `style` を画像ごとに外す指定（`style: false` など）が無い。
