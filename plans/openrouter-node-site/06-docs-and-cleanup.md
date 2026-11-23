---
type: Plan Step
status: done
---

# Step6: 参照箇所・SSOT・ドキュメントの更新

## やること

- 旧 `model-list`・`model-select` を指している説明とリンクを、新 CLI とサイトに書き換える。
- `site/` の責務説明に `openrouter-site/` を足す。
- CLI `openrouter-models` を `registry/repo-tools.yaml` に登録し、tools-site とリリース（`release: true`）の対象にする（ユーザー確認済み）。

## 読むべきファイル

### 実行推奨 Grep（優先度高）

- `rg -n "model-list|model-select|tools/openrouter" --hidden -g '!.git' -g '!**/node_modules/**' -g '!**/output/**'` — 書き換え対象の洗い出し（スキルの `output/` 配下は外部ドキュメントのコピーなので対象外）

### 規約

- `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — ツール変更時の手順
- `maintenance/docs/repo-layout.md` — 置き場所の判定基準、サブモジュールの 2 段階コミット

## 触るファイル

- `tools/README.md`（変更）— `openrouter/` 節を 1 CLI＋サイトへのリンクにし、「`repo-tools.yaml` には載せていない」の記述と末尾の未登録ツールの列挙から `openrouter` を外す
- `maintenance/docs/tools-directory-layout.md`（変更）— `openrouter/` の説明、「パッケージ+tests/」の例（Python の model-select → 別の例に差し替え）
- `maintenance/docs/skill-tool-relations.md`（変更）— 「グループフォルダ」の記述
- `tools/llm/aim/README.md`（変更）— 価格の最大値採用の説明で model-select を参照している箇所
- `site/AGENTS.md` / `site/README.md`（変更）— サイトの一覧に `openrouter-site`（AWS）を追加
- `skills/plugins/topics/skills/openrouter-docs/SKILL.md`（必要なら変更）— モデル比較の入口として CLI とサイトを紹介するか検討する
- `skills/plugins/topics/skills/openrouter-docs/references/models-pricing-benchmarks.md`（変更）— Step1 で分かった API の現状に合わせる（詳細は [progress/01-research-results.md](progress/01-research-results.md)）
  - `coding_index`・`agentic_index` が null になったこと、新しく増えた index のキー
  - `limit` の上限超過は 400 になること、省略すると全件が返ること、既定で出力モダリティが絞られること
  - `sort` の値の追加、`~` エイリアスと `alias_target`、`endpoints` の意味の変化
  - SKILL.md・references を変えたら `meta.version` を上げる
- `registry/repo-tools.yaml`（変更）— `openrouter-models` を `release: true` で登録。先に `tools/.github/workflows/tool-release.yml` が Node のパッケージを扱えるか（aim2 等の前例）と、workspace の兄弟パッケージに依存しない条件を満たすかを確かめる
- `site/tools-site/`（変更・必要なら）— 登録したツールのページが生成されるか確かめ、手書きのページが要るなら足す
- ルート直下の `repo-tools.yaml`（生成コピー）— 手で直さず、生成スクリプトで再生成されることを確かめる
- `maintenance/docs/repo-layout.md`（変更）— `site/` のパッケージが `tools/` のパッケージに依存する形と、そのときのコミット手順

## 決定事項・注意点／落とし穴

- スキルの `output/`（`llms-full.txt` 等）や Claude Code ドキュメントのコピーに出てくる `model-select` 等の語はこのリポジトリのツールと無関係なので触らない。
- `docs/` や `maintenance/docs/` の OKF 文書は frontmatter の `description` にもツール名が入っていることがある。本文と一緒に直す。
- サブモジュール（`tools/`・`site/`・`skills/`）ごとにコミットしてから、アンブレラでポインタと umbrella 側の変更をまとめてコミットする。

## ルール更新ポイント

- `site/AGENTS.md`（このステップで変更）: 「このフォルダの責務」に `openrouter-site/`（Vite＋AWS）を追加
- `maintenance/docs/repo-layout.md`（このステップで変更）: サブモジュールをまたぐ `workspace:*` 依存の扱い
- `maintenance/docs/tools-directory-layout.md`（このステップで変更）: Node パッケージの tools がサイトと `core` を共有する形を例として 1 行足す

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「Grep で洗い出し→書き換え」「repo-tools.yaml 登録と tools-site の確認」「サブモジュールごとのコミット」の 3 TODO。

## 実行中に判明した変更

- Step1 の結果を反映した: openrouter-docs の references の更新を、任意ではなく必須の作業として足した。
- 実装で決めた細部（2026-11-23）:
  - `tools/.github/workflows/tool-release.yml` は uv 専用だったので、`release: true` にする前に Node 分岐を足した。`package.json` を持つディレクトリは `pnpm install --no-frozen-lockfile`→`pnpm build`→`pnpm pack` の tarball を Release に添付する。lockfile と `allowBuilds` はアンブレラにしか無いので、CI では一時的な `pnpm-workspace.yaml`（`allowBuilds: {esbuild: true}`）を書いて単体ビルドする。手元で `git ls-files` のコピーに同じ手順を当て、tarball の `dist/cli.js` が動くことを確かめた。
  - `openrouter-models` の `package.json` に `files: ["dist"]` を足した（`dist/` は gitignore なので、無いと tarball に入らない）。clone なしのピン留めは `pnpm add -g <Release の tgz URL>`（README と `docs/integrations/cli-tools.md`）。
  - `registry/repo-tools.yaml` のキーは `openrouter-models`、`install` は `cd tools/openrouter && pnpm install && pnpm build && pnpm add -g .`。tools-site の生成スクリプトで `openrouter-models.md` が出ることを確かめた。
  - `maintenance/docs/repo-layout.md` に「サブモジュールをまたぐパッケージ依存」節を足した。`site/AGENTS.md` からそこへリンクする。
  - `tools/llm/aim/README.md` には model-select への参照がもう無かったので触っていない。`openrouter-docs/SKILL.md` は本文を変えず（references の更新に伴う `meta.version` のバンプのみ）。
