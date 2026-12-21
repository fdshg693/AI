---
type: Plan Step
status: implementing-done
---

# Step 04: 日本語文書の機械校正スキル（textlint）を作る

## やること

`skills/plugins/doc-tools/skills/ja-proofreading/` を新規に作る。Markdown の日本語文書に textlint（workspace の外の使い捨てフォルダに `pnpm add` したもの）を当て、指摘を読んで直す手順のスキル。自動修正（`--fix`）できる指摘と、人（エージェント）が判断して直す指摘を分けて扱う。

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
- **実行方法**（Step 02 で確認）: `pnpm dlx` ではプリセットを読めない（`Failed to load packages`）。workspace の外の使い捨てフォルダ（例: OS の一時フォルダ下の `ja-proofreading-textlint/`）に `pnpm --dir <dir> add textlint textlint-rule-preset-ja-technical-writing` し、`<dir>/node_modules/.bin/textlint --rules-base-directory <dir>/node_modules --config <設定> <file>` で実行する。**対象リポジトリの中（`temp/` を含む）で `pnpm add` しない**（pnpm workspace だとルートの lockfile が書き換わる。避けられなければ `--ignore-workspace`）。フォルダの場所は OS ごとに書き、Windows でも動く形にする。
- `allowed-tools` は `Bash(pnpm --dir *)` と textlint の実行（パスの書き方に合わせたルール）にする。`meta.requires_install` は `pnpm`。`requires_env` は無し。
- 自動修正できる規則（`ja-no-abusage`・`ja-no-mixed-period`・`ja-no-redundant-expression`・`no-hankaku-kana`・`no-nfd`・`no-zero-width-spaces`・jtf-style の一部）は `--fix --dry-run --format diff` で差分を見せてから `--fix`。文体の混在・ら抜き・助詞の連続などは読んで直す。
- 既定設定ではまず `sentence-length`・`max-kanji-continuous-len` を外す。`max-ten`・`no-doubled-joshi`・`ja-spacing` 系は (2) の指摘量を見て決める。frontmatter とコードブロックは既定で校正されない（追加設定は不要）。
- 注意: 規則によってはこのリポジトリの既存文書に大量の指摘が出る。スキルは「依頼された文書だけを対象にする」と明記し、リポジトリ全体に当てない。

## ルール更新ポイント

- なし。リポジトリの文体規約へ textlint を組み込む（lefthook 等）のはこのプランの範囲外。

## 進め方

- **実行主体**: メインエージェントが直接進める。
- **TODO化**: (1) SKILL.md・設定・README、(2) このリポジトリの docs 1 本に実際に当てて、指摘の量と誤検知を確認して規則を調整、(3) `skills/` でコミット → アンブレラでポインタ更新。

## 実行中に判明した変更

- 実行は `pnpm --dir <tl> exec textlint` にした（`--rules-base-directory` 不要、許可ルールは `Bash(mkdir -p *), Bash(pnpm --dir *)`）。対象と設定は絶対パスで渡す。設定ファイル名は `textlintrc.json`。
- `ja-spacing` は入れない、`max-ten`・`no-doubled-joshi` は残す、`ja-no-mixed-period` に `:` を許可。`--fix` は直せない指摘が残っても終了コード 0 なので再実行を必須にした。根拠は [progress/04-implementation-notes.md](progress/04-implementation-notes.md)。
