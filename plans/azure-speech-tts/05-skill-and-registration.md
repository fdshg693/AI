---
type: Plan Step
status: implementing-done
---

# Step5: 使い方スキルと登録・ドキュメント

> [04-dialogue.md](04-dialogue.md) の続き。

## 実行中に判明した変更

- 実装（2026-11-23）: TODO(1)〜(3) を完了。プランからの差分は次のとおり。
  - `release: true` にした（ユーザー確認済み）。tools-site のページは `repo-tools.yaml` と `tools/azspeech/README.md` から自動生成されるので、手で足すものは無い。`docs/integrations/cli-tools.md` のタグ+Release の表にも足した。
  - スキルは `SKILL.md`（`azspeech --ai-help` の埋め込み・`say`/`dialogue` の選び方・手順・課金）と `dialogue.md`（声の選び方・台本の書き方）の 2 本にした。声の手がかりには `voices --json` の `VoiceTag`（`VoicePersonalities`・`TailoredScenarios`）を使い、ja-JP の声の表をスナップショットで載せた。
  - サブエージェントの試用（先生と生徒の対話を mp3 に）で、子どもの声が無いときの代わり方、落ち着いた人物の声の候補、声の割り当てを確認するタイミング（短い台本は確認せず進め、合成後に示す）、かな書きにする語の判断基準、「……」と `pause` の使い分け、`pause` が行の前に入ることが足りないと分かり、`dialogue.md` に書き足した。
  - `skill-tools.example.yaml` の `install_skills` には足さない（このリポジトリの保守作業では使わない）。
  - `azspeech` を `uv tool install --editable tools/azspeech` で PATH に入れた（スキルの `!` 埋め込みに必要）。
  - 気づいた CLI 側の改善点（未対応）: `dialogue --dry-run` が声の一覧と照合したかどうかを表示しない。

## やること

- AI がテキストや対話文を音声化するときの手順を教えるスキル `azspeech-cli` を `tools/_plugin/my-tools/skills/` に作る。内容は、声の選び方（`voices` で候補を出し、話者の性格・年齢・性別に合う声とスタイルを選ぶ）、台本の書き方（自然に聞こえるための句読点・間合い・スタイルの付け方）、合成前の `--dry-run` 確認、出力パスの扱い。
- `azspeech` を `registry/repo-tools.yaml` に登録し、`tools/README.md`・`docs/integrations/cli-tools.md` に載せる。

## 読むべきファイル・実行推奨Grep

**付属スキルの規約を確認するため（優先度: 高）**

- 読む: `maintenance/docs/tool-companion-skills.md` — 置き場所、セットアップを扱わない責務の境界、frontmatter の `meta`
- 読む: `tools/_plugin/my-tools/skills/tav-cli/SKILL.md`・`README.md` — 前提条件のコメントの書き方と、目的別に本文を分ける形
- 読む: `registry/meta_field.yaml` — `meta:` の各フィールドの意味

**登録と生成物を確認するため（優先度: 中）**

- 読む: `maintenance/docs/repo-tools-config.md` — `repo-tools.yaml` の項目と検査
- 読む: `maintenance/plugin/skills/committing/SKILL.md` — lefthook が再生成するもの（`CATALOG.md` など）と 2 段階コミット
- Grep: `tav` in `docs/integrations/cli-tools.md`・`docs/integrations/justfile` — CLI の導入手順の載せ方

## 触るファイル

### 新規

- `tools/_plugin/my-tools/skills/azspeech-cli/SKILL.md` — 入口。前提条件（`azspeech` のインストールとキー）、単発の音声化と対話の音声化の手順
- `tools/_plugin/my-tools/skills/azspeech-cli/README.md` — メンテナ向けの設計意図
- `tools/_plugin/my-tools/skills/azspeech-cli/dialogue.md`（必要なら） — 台本の書き方と声の選び方の詳細

### 変更

- `registry/repo-tools.yaml` — `azspeech` を追加（`path: tools/azspeech`、`install: uv tool install --editable tools/azspeech`、`description: tools/azspeech/pyproject.toml#project.description`）
- `tools/README.md` — 「カテゴリに入れていないツール」に追加
- `docs/integrations/cli-tools.md` — 導入手順と、frontmatter の `description` のツール名の列挙
- `docs/integrations/justfile` — `*-local` と `*-git` のレシピを対で追加
- `skill-tools.example.yaml` — `install_skills` に `azspeech-cli` を足すかを判断する（このリポジトリの作業で使うなら足す）
- lefthook が再生成するファイル（`tools/_plugin/my-tools/skills/CATALOG.md`、ルート直下の生成コピーなど）

## 決定事項・注意点／落とし穴

| 決定                                                                                                            | 理由                                                                                                     |
| --------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| スキルは `tools/_plugin/my-tools/skills/` に置く                                                                | 本文が `azspeech` のインストールを必須にしているので、`repo-layout.md` の判定基準で tools 付属スキル     |
| スキルはセットアップをしない。前提が無ければ `tools/azspeech/README.md` へ案内する                              | `tool-companion-skills.md` の責務の境界                                                                  |
| フラグの表はスキルに転記せず、`azspeech --ai-help` を正本にする                                                 | `aim-cli` と同じく、CLI の変更でスキルが古くならないようにする                                           |
| `release: true` にするかはユーザーに確認する                                                                    | true にすると tools-site（`site/tools-site/`）とリリース workflow に載る。確認するときにこの影響を添える |
| アンブレラの `registry/repo-tools.yaml` への登録を先にファイルへ書いてから、`tools/` の中でスキルをコミットする | pre-commit がスキルの `requires_repo_tools` をアンブレラの登録と照合する可能性がある                     |

- スキルの `meta` には `requires_repo_tools: azspeech`、`requires_install: uv tool install --editable tools/azspeech`、`requires_env: AZURE_SPEECH_KEY, AZURE_SPEECH_REGION`（出力先を変える環境変数を作ればそれも）、`dependencies`（`httpx` など）を書く。
- 生成物の再生成は lefthook に任せ、同じ検査コマンドを手で先に叩かない（`changing-skills-and-tools` スキルの手順）。

## ルール更新ポイント

- `tools/README.md`（変更）: 索引に 1 行
- `tools/_plugin/my-tools/skills/azspeech-cli/README.md`（新規）: スキルの設計意図と、CLI を変えたときに見直す箇所

## 進め方

- **実行主体**: メインエージェント。スキルを書いたら、別のサブエージェントに「このスキルだけを読んで、見本の対話文を音声化する」を試してもらい、迷った箇所を直す。
- **TODO化**: (1) `registry/repo-tools.yaml` への登録をファイルに書く、(2) スキルの作成と試用、`tools/` でコミット、(3) 索引とドキュメント、アンブレラでコミット、の 3 項目。
