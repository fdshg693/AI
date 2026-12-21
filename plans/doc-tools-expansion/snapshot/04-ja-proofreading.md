---
type: Plan Step
status: ready
---

# Step 04: 日本語文書の機械校正スキル（textlint）を作る

## やること

`skills/plugins/doc-tools/skills/ja-proofreading/` を新規に作る。Markdown の日本語文書に textlint を `pnpm dlx` で当て、指摘を読んで直す手順のスキル。自動修正（`--fix`）できる指摘と、人（エージェント）が判断して直す指摘を分けて扱う。

## 読むべきファイル

- 前提の調査結果: [02-research-outputs.md](02-research-outputs.md) の「調査結果」（実行コマンド、プリセット、外す規則）
- 書き方の規約: [writing-skill](../../skills/plugins/cc-knowledge/skills/writing-skill/)、[registry/meta_field.yaml](../../registry/meta_field.yaml)
- 同梱ファイルの参照の仕方: [doc-transcription/SKILL.md](../../skills/plugins/doc-tools/skills/doc-transcription/SKILL.md)（`${CLAUDE_SKILL_DIR}` の扱い）

## 触るファイル

- 新規 `skills/plugins/doc-tools/skills/ja-proofreading/SKILL.md` — 呼ぶ条件、実行コマンド、指摘の直し方（自動修正 → 残りを読んで直す → 規則に合わない指摘は直さず理由を伝える）、対象外
- 新規 `skills/plugins/doc-tools/skills/ja-proofreading/textlintrc.json`（名前は調査結果で決める）— 既定の規則セット。対象リポジトリに `.textlintrc*` があればそちらを優先する
- 新規 `skills/plugins/doc-tools/skills/ja-proofreading/README.md` — 規則の選定理由（メンテナ向け）

## 決定事項

- スキル名は `ja-proofreading`（日本語の文書校正であることが名前で分かる）。
- 対象は Markdown とプレーンテキスト。コードブロック・frontmatter は校正しない（調査結果に従って設定）。
- 対象リポジトリの設定ファイルがあればそれを使い、無いときだけ同梱の既定設定を `--config` で渡す。対象リポジトリに設定ファイルを勝手に作らない。
- 自動修正は差分をユーザーに見せられる形（git 管理下など）でだけ行う。
- `allowed-tools: Bash(pnpm dlx *)`。プリセットが `pnpm dlx` で解決できなかった場合（Step 02）は、`temp/` 配下に使い捨てで `pnpm add` して実行する手順に切り替え、`allowed-tools` もそれに合わせる。`meta.requires_install` は `pnpm`。`requires_env` は無し。
- 注意: 規則によってはこのリポジトリの既存文書に大量の指摘が出る。スキルは「依頼された文書だけを対象にする」と明記し、リポジトリ全体に当てない。

## ルール更新ポイント

- なし。リポジトリの文体規約へ textlint を組み込む（lefthook 等）のはこのプランの範囲外。

## 進め方

- **実行主体**: メインエージェントが直接進める。
- **TODO化**: (1) SKILL.md・設定・README、(2) このリポジトリの docs 1 本に実際に当てて、指摘の量と誤検知を確認して規則を調整、(3) `skills/` でコミット → アンブレラでポインタ更新。
