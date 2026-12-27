---
type: Plan
status: implementing-in-progress
steps: # 上から実行順。1 ステップ = 1 コミットで、触るリポジトリは 1 つ
  ci: done # アンブレラ: aim の型検査・テスト・ビルドを CI で動かす
  install-skills: done # skills: aim の導入コマンドの文を揃える
  install-tools: todo # tools: aim・linear-cli・pwq・pwdo の導入コマンドの文を揃える
  install-registry: todo # アンブレラ: install の文字列を直し、skills と tools のポインタを進める
  docs: todo # アンブレラ: .env の例と、OpenRouter のキーの説明を直す
  required-check: todo # アンブレラ: aim のジョブを必須チェックにする（main に入った後。ユーザーの承認が要る）
  wrap-up: todo
---

# aim の CI と導入コマンドの直し 実装プラン

## やること

`aim` を Python 製から Node 製に入れ替えて残った問題と、同じ原因で壊れているほかの Node ツールの導入コマンドを直す。

- **ci**: `umbrella-check.yml` に `aim` のジョブを足す。Python 版の pytest は `workspace-tests` で動いていたが、Node 版は uv workspace に無いので何も動いていない。
- **install-skills / install-tools / install-registry**: `skill-tools tools install` を新しい clone で実行しても、動くコマンドが入るようにする。

  | ツール        | 今の `install` を新しい clone で実行した結果 | 直した後の `install`（`cd <path> &&` の後）     |
  | ------------- | -------------------------------------------- | ----------------------------------------------- |
  | `aim`         | `dist/cli.js` が無く起動しない               | `pnpm install && pnpm build && pnpm add -g .`   |
  | `pwq`・`pwdo` | 同上                                         | 同上                                            |
  | `linear-cli`  | `@linear/sdk` が無く起動しない               | `pnpm install && pnpm add -g .`（ビルドは無い） |

- **docs**: `.env` を読まない tav について、`.env` を例に挙げている所・`.env` にキーを置くよう案内している所と、`openrouter-key` の説明を直す。
- **required-check**: `aim` のジョブを `main` の必須チェックに加え、それを書いた文書を合わせる。

対象外: `pwq`・`pwdo`・`linear-cli` の CI（テストが無い）。`aim` 本体の直し（tools の `plans/aim-followups.md`）。

## 読むべきファイル・実行推奨Grep

**CI のジョブの形と決まりを確かめるため（ci・required-check。優先度: 高）**

- 読む: `.github/workflows/umbrella-check.yml` の `npminspect` — uv workspace に無い Node ツールのジョブの見本
- 読む: `maintenance/docs/ci-policy.md` の「制限時間」「必須チェック」「メンバーやジョブを足すとき」
- 読む: `maintenance/plugin/skills/configuring-github/SKILL.md` の「`main` の必須チェック（ruleset）」 — `rules` は丸ごと置き換わる

**導入コマンドの置き換え漏れを防ぐため（install-\*。優先度: 高）**

- 読む: `registry/repo-tools.yaml` の `npminspect` — 揃える先の形
- Grep: `pnpm add -g`（`node_modules/`・`output/`・`CATALOG.md` を除く。`skills/` と `tools/` も）
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — 下流の確認と `meta.version`

**説明を直す所の前後を確かめるため（docs。優先度: 中）**

- 読む: `maintenance/docs/tool-conventions.md` の「設定の置き場所の選び方」と「固定パスの `.env`」
- 読む: `tools/web-research/ctx7/ctx7_core/environment.py` — 差し替える例。パッケージの 1 つ上の `.env` を固定で読む
- 読む: `maintenance/docs/device-setup.md` — `fix`・`why` の書き方

## 触るファイル

**ci**（アンブレラ）

- 変更: `.github/workflows/umbrella-check.yml` — `aim` ジョブを足す

**install-skills**（skills）

- 変更: `plugins/topics/skills/` の `ai-sdk-docs`・`apify-docs`・`ccusage-docs`・`linear-docs`・`vercel-docs`、`plugins/ai-tools-knowledge/skills/` の `kilo-code-docs`・`vscode-copilot-docs` の `SKILL.md` — `requires_install` と、同じ文を引いている本文の 1 行
- 変更: `plugins/cc-knowledge/skills/writing-skill-web/` の `SKILL.md`（frontmatter と本文 2 か所）・`web-patterns-reference.md`
- 生成: 各プラグインの `skills/CATALOG.md`

**install-tools**（tools）

- 変更: `_plugin/my-tools/skills/aim-cli/` の `SKILL.md`（冒頭のコメントと `requires_install`）・`README.md`
- 変更: `_plugin/my-tools/skills/linear-cli/SKILL.md`（同上）
- 変更: `_plugin/my-tools/skills/browser-context-tools/SKILL.md` — `requires_install` の `pwq` と `pwdo`
- 変更: `linear-cli/README.md` — 「インストール」に `pnpm install` を足す
- 生成: `linear-cli/package.json` の patch 版（pre-commit が上げる）、`_plugin/my-tools/skills/CATALOG.md`

**install-registry**（アンブレラ）

- 変更: `registry/repo-tools.yaml` の `aim`・`linear-cli`・`pwdo`・`pwq`
- 変更: `registry/meta_field.yaml` の `requires_install` の例、`maintenance/docs/tool-companion-skills.md` の frontmatter の例
- 更新: `skills`・`tools` のポインタ
- 生成（手で直さない）: ルートの `repo-tools.yaml`、`.claude-plugin/skill-catalog.json` など

**docs**（アンブレラ）

- 変更: `maintenance/docs/tool-conventions.md` — 「固定パスの `.env`」のコード例の、パッケージ化したツールのパス
- 変更: `docs/integrations/cli-tools.md` — tav のキーの置き場所。`tools/web-research/tav-cli/README.md` の説明に合わせる
- 変更: `registry/device-setup.yaml` の `openrouter-key` の `fix`
- 生成: `docs/integrations/device-setup.md`

**required-check**（アンブレラと GitHub の設定）

- 変更: GitHub の ruleset `main-required-checks`（id 30498559）
- 変更: `maintenance/docs/ci-policy.md` の「必須チェック」、`maintenance/plugin/skills/configuring-github/SKILL.md` の「4 つのジョブ」・表・JSON（`meta.version` も上げる）

## 決定事項・注意点／落とし穴

| 決定                                                                        | 理由                                                                                                                                                                                                                                                                     |
| --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `aim` のジョブは `npminspect` に混ぜず、別に作る                            | `npminspect` は必須チェックの名前なので、中身に合わせて改名すると ruleset も順番どおりに直すことになる。別ジョブなら並列に動き、待ち時間は延びない                                                                                                                       |
| ジョブの手順は `npminspect` と同じ（型検査・テスト・ビルド・`--version`）   | ビルドして起動する所まで見れば、`dist/` が作れない壊れ方も見つかる。`timeout-minutes` は最低値の 10                                                                                                                                                                      |
| `aim` のジョブは必須チェックにする                                          | Python 版のテストは必須の `workspace-tests` に入っていた。必須にしないと、入れ替え前より弱いままになる                                                                                                                                                                   |
| `linear-cli`・`pwq`・`pwdo` の `install` も、このプランで直す               | 原因も直し方も `aim` と同じで、直す場所も同じファイル                                                                                                                                                                                                                    |
| `requires_install` は、`install` と同じ文に揃える                           | 食い違うと、どちらが正しいか分からない                                                                                                                                                                                                                                   |
| skills と tools のプランを分けず、ステップを分ける                          | 文を置き換えるだけで、単独のプランにする中身が無い。1 ステップが触るリポジトリは 1 つなので、コミットは混ざらない                                                                                                                                                        |
| サブモジュールの 2 ステップを先にし、ポインタは `install-registry` で進める | アンブレラのどのコミットでも、`install` とスキルの文が揃う                                                                                                                                                                                                               |
| `openrouter-key` の検査は変えず、`fix` に各ツールの `.env` のことを足す     | `aim`・`pwq`・`pwdo`・`skill-tools index` は自分のフォルダの `.env` も読むが、互いのものは読まない。全部に効くのは環境変数だけなので、環境変数だけを見る今の検査は正しい。`fix` には「各ツールの `.env` でも動くが、そのツールにしか効かず、`missing` のまま出る」と書く |

- `requires_install` はカンマ区切り。新しい文にカンマは無いので、そのまま置き換えられる。`browser-context-tools` は 2 つの文がカンマで並ぶ。
- 直すスキルは、すべて `meta.version` を上げる。上げないと pre-commit が止まる。
- `pnpm install` をツールのフォルダで実行すると、workspace 全体の依存が入る。`pnpm-workspace.yaml` のパスを変えない限り `pnpm-lock.yaml` は変わらない（確認済み）。変わったら、コミットせずに原因を見る。
- 次は直さない。`maintenance/scripts/` と `tools/skill-tools/` のテストや docstring にある `pnpm add -g .` は、文字列の扱いを試す例。`pwdo/src/passthrough.ts` のメッセージと `context-saving-explore.md` は、`pnpm install` と `pnpm build` を既に案内している。
- 手元の `aim` は `tools/llm/aim` へのリンク。`skill-tools tools install` を手元で試すと、グローバルの登録が書き換わる。試すときは、一時フォルダの clone と、別の `PNPM_HOME`（その `bin` を `PATH` の先頭に置く）を使う。
- サブモジュールに `plans/` 以外の未コミットの変更があると、`install-registry` 以降のコミットは pre-commit で止まる。着手前に `skills` にあった無関係な変更は、`install-skills` の時点で無くなっていた。また出たときの扱いは `plans/AGENTS.md` の「ポインタの更新が検査で止まったとき」に従う。
- `aim` のテストは本物の `logs/` に書く。CI では害が無い。直すのは tools の `plans/aim-followups.md` で、順番は問わない。

### 着手前に確かめたこと（2026-12-28、macOS、pnpm 12.29.0）

- コミット済みの内容だけの clone と、空の `PNPM_HOME` で、上の表の「今の結果」になった。直した後の文では 4 つとも起動した。
- 別の clone で、`pnpm install --frozen-lockfile --filter aim`、型検査、テスト 133 件、ビルド、`node tools/llm/aim/dist/cli.js --version` が通った。API キー・`.env`・`models.json` は要らない。テストは約 2 秒。
- Linux と Windows では試していない。Linux は、`ci` のジョブが初めて動いたときに分かる。

## ルール更新ポイント

- 新しい規則は足さない。
- `maintenance/docs/tool-conventions.md` — 例を直すだけ（docs）。
- `maintenance/docs/ci-policy.md` と `configuring-github` スキル — 必須チェックの一覧に `aim` を足す（required-check）。

## 進め方

- **実行主体**: メインエージェント。`install-skills` は同じ文の置き換えなので、委任しない。
- **ステップごとの確認**
  - ci: ジョブと同じコマンドを手元で流す。CI での結果は、push した後に見る。
  - install-skills・install-tools: 上の Grep で、古い文が「直さない」と決めた所にだけ残ることを見る。
  - install-registry: 一時フォルダの clone で、`registry/repo-tools.yaml` の 4 つの文をそのまま実行し、起動するかを見る。
  - docs: `docs/integrations/device-setup.md` の生成結果を見る。
- **required-check の前に止まる**: `aim` のジョブが `main` に入って 1 回以上通るまで着手できない。`docs` まで終えたら `paused` にし、push と PR はユーザーに任せる。ruleset は、送る JSON を見せて承認を得てから変える。

## 報告事項

- [ ] `aim` の `test` は glob を引用符で囲んでいない（`npminspect` は囲んでいる）。今は全件動くが、`tests/` にサブフォルダを作ると、sh が先に展開して直下のテストが漏れる（着手前の確認）

## 完了記録
