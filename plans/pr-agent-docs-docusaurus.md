---
type: Plan
status: implementing-in-progress
steps:
  allow-placeholder-token: done
  update-skill: done
  update-template-docs: done
  wrap-up: paused
---

# pr-agent-docs を上流の Docusaurus 移行に追従させる 実装プラン

> 経緯は[ラフプラン](pr-agent-docs-docusaurus/rough/01-initial-idea.md)。調査は済んでいる（下の「確かめたこと」）。

## やること

上流 `The-PR-Agent/pr-agent` が MkDocs から Docusaurus に移り、目次 `docs/docs/summary.md` が無くなったため、`pr-agent-docs` スキルの取得が 404 で止まる。ページの列挙を Git Trees API に変え、索引 `output/summary.md` を自前で作るようにして、同梱のスナップショットも新しい構成に入れ替える。

- `allow-placeholder-token`: 新しい `installation/gitlab.md` の伏せ字トークンが secretlint に止められないようにする（アンブレラ）
- `update-skill`: スクリプト・テスト・`SKILL.md`・`output/` をまとめて新しい構成にする（`skills/`。続けてアンブレラでポインタを更新する）
- `update-template-docs`: `pr-agent-docs` を「目次方式の実例」と書いている `writing-skill-web` の説明を直す（同上）

完了条件: `--force` で全ページが取れ、`output/` の中身が `_meta.json` の `files` と `_meta.json` 自身に一致し（古いページが残らない）、テストとコミット時のフックが通る。

## 確かめたこと

2026-12-26、上流 `7d2f080` で確認した。

- `docs/docs/` のページは 43 件（`.md` 41、`.mdx` 2）。`sidebars.js` に載る 42 件と、意図して載せていない `index` で、全件と一致する。下書きや部品は混ざっていない。
- Git Trees API は 881 件で `truncated: false`。
- 全ページに frontmatter の `title` がある。`description` があるのは `index.mdx` と `core-abilities/agent_skills.md` だけ。
- `.mdx` はどちらもそのまま読める。`index.mdx` は import と装飾のタグが混ざるだけで、`commands/improve.mdx` は普通の Markdown。
- `writing-skill-web` の雛形 `download_github_docs.py` を無改造で動かすと、43 件と索引が取れた。逐次取得で約 22 秒。
- `installation/gitlab.md` にある伏せ字（`glpat-` の後に `x` が 24 個）が secretlint の GitLab トークン検査に当たり、このままではコミットできない。`x` だけの並びに限って許すと 43 件が通り、でたらめな英数字のトークンは、`glpat-x` で始まるものも含めて引き続き検出された。
- コミット時の Prettier は `:::note` などの行を変えない。

## 読むべきファイル・実行推奨Grep

**移植元と今の実装の差を見るため（優先度: 高）**

- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/download_github_docs.py` の `list_via_tree`・`safe_rel`・`parse_frontmatter_fields`・`build_summary`
- 読む: `skills/plugins/cicd/skills/pr-agent-docs/download_pr_agent_docs.py` 全体と `SKILL.md`

**テストの書き方を揃えるため（優先度: 中）**

- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/tests/test_download_github_docs.py` — `gh` を偽物に差し替える方法
- 読む: `skills/plugins/cicd/skills/diagnosing-actions/tests/test_actions_report.py` の冒頭 — スキル直下のスクリプトの読み込み方

**古い記述の残りを探すため（優先度: 中）**

- Grep: `summary\.md|TOC|tools/` を `skills/plugins/cicd/skills/pr-agent-docs/` の `SKILL.md` とスクリプトに
- Grep: `pr-agent-docs` をリポジトリ全体に（生成物の `CATALOG.md`・`skill-catalog.json` は直さない）

## 触るファイル

`allow-placeholder-token`（アンブレラ）

- 変更: `.secretlintrc.json` — GitLab の規則に、伏せ字だけを許す `allows` を足す

`update-skill`（`skills/`）

- 変更: `skills/plugins/cicd/skills/pr-agent-docs/download_pr_agent_docs.py` — 列挙・索引・削除・書き込みの順序
- 新規: `skills/plugins/cicd/skills/pr-agent-docs/tests/test_download_pr_agent_docs.py`
- 変更: `skills/plugins/cicd/skills/pr-agent-docs/SKILL.md` — 「スナップショットの範囲」、カテゴリの目安（`tools/` → `commands/`、`overview/` を追加）、パスの例、`.mdx` があること、索引に無い話題は `output/` を Grep してから「無い」と答える手順、`description`（消えた `interactivity` を外し、Gitea を足す）、`meta.version`
- 再生成: `skills/plugins/cicd/skills/pr-agent-docs/output/` — スクリプトの `--force` で作る。手で直さない

`update-template-docs`（`skills/`）

- 変更: `skills/plugins/cc-knowledge/skills/writing-skill-web/web-patterns-reference.md` 1.12 節 — `pr-agent-docs` を全列挙方式の実例に移す。目次方式は `--toc` の説明だけにする
- 変更: `skills/plugins/cc-knowledge/skills/writing-skill-web/SKILL.md` — `meta.version` だけ

## 決定事項

| 決定                                                                                    | 理由                                                                                                                                                                                                     |
| --------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Git Trees API で `docs/docs/` 以下の `.md`・`.mdx` を全部取る。`sidebars.js` は読まない | 今は目次の掲載分と全件が一致し、差が無い。JavaScript の解析は上流の書き方の変更で壊れる                                                                                                                  |
| `truncated` が返ったらエラーで止める。Contents API での取り直しは作らない               | 今は 881 件で上限に遠い。欠けた一覧で古いページを消すほうが危ない                                                                                                                                        |
| 索引は `title` で作り、`description` があれば添える。見出しの抽出はしない               | 全ページに `title` がある。本文は Grep で探せる                                                                                                                                                          |
| `.mdx` は拡張子も中身も変えずに保存する                                                 | ページ間のリンク（`improve.mdx` への参照が 6 か所）と上流 URL がそのまま通る                                                                                                                             |
| 全ページをメモリに取り終えてから書き始め、`_meta.json` は最後に書く                     | 取得の途中で失敗しても前の `output/` が丸ごと残る。書き込み中に止まっても `_meta.json` が古いままなので、7 日を過ぎていれば次回取り直す                                                                  |
| 消すのは、前回の `_meta.json` の `files` にあって今回の一覧に無いものだけ               | 記録に無いファイルを巻き込まない。上流から消えた 14 件（`tools/` の 11 件、`index.md`、`installation/pr_agent.md`、`core-abilities/interactivity.md`）は今の `_meta.json` に載っているので、これで消える |
| 雛形を呼び出さず、必要な関数だけを写す                                                  | スキルは単体で配布されるので、別スキルのファイルに依存できない                                                                                                                                           |
| 逐次取得のままにする                                                                    | 22 秒かかるのは 7 日に 1 回だけ。並列化は GitHub のレート制限に触れやすくなる                                                                                                                            |

## 注意点・落とし穴

- コミットの順は `.secretlintrc.json` が先。`skills/` のフックもアンブレラのこの設定を読むため、逆にすると `output/` のコミットが止まる。
- `allows` は `/^glpat-x+$/` のように前後を固定する。照合は部分一致なので、既存の `/ghp_x+/` と同じ書き方だと `glpat-x` で始まる本物のトークンまで許す。
- アンブレラには別の作業のステージ済み変更があることがある（プラン作成時は `registry/models.yaml`）。コミット前に `git diff --staged` を見て、自分の変更だけを入れる。
- [auto-refactor-found-bugs の Step 5](auto-refactor-found-bugs/05-writing-skill-web.md) も `writing-skill-web/SKILL.md` の `meta.version` を上げる。順序の依存は無く、後から着手した側がその時点の版から上げる。
- `_meta.json` の `files` は消すパスの元になる。`output/` の外を指す値（`..`・絶対パス）は無視する。壊れている・無いときは何も消さない。
- 削除で空になったフォルダ（`output/tools/`）も消す。
- 一覧が 0 件ならエラーにする。上流がまた移動したときに、`output/` を空にしないため。
- 上流に `summary.md` が戻ってきても、自前の索引とぶつからないよう一覧から除く。
- `output/` の `.md` はコミット時に Prettier が整形するので、上流の原文とは空白などが違う。前からの挙動で、直さない。
- `SKILL.md` の例に使うパスは、更新後の `output/` に実在するものにする。

## 検証

- テスト（`gh` は偽物）: `.md`・`.mdx` だけを列挙する／`truncated` と 0 件はエラー／途中の取得失敗で `output/` が変わらない／記録にある古いページと空フォルダは消え、記録に無いファイルは残る／`output/` の外を指す記録を無視する／7 日以内は取得しない。
- 実行: `uv run pytest skills/plugins/cicd/skills/pr-agent-docs/tests`。CI はこのフォルダを回さないので、手元の実行が唯一の確認になる。
- 配置先での動作: `SKILL.md`・スクリプト・古い `output/` を scratchpad の別フォルダに写して `--force` で動かす。終了コード 0、`_meta.json` の `files` が索引を含めて 44 件前後（上流の増減は許す）、索引のリンク先がすべて実在、`output/` の実ファイルが `_meta.json` の `files` と `_meta.json` 自身に一致することを確かめる。続けて `--force` 無しで動かし、取得を飛ばすことも見る。
- 上のフォルダで `gh` を PATH から外して `--force` で動かし、終了コードが 0 以外で `output/` が変わらないことを確かめる。

## ルール更新ポイント

- `web-patterns-reference.md` 1.12 節の実例の記述（`update-template-docs` で直す）。
- 新しいルールファイルは作らない。`gh` と `uv` 以外の前提は増えないので、`registry/device-setup.yaml` も変えない。

## 進め方

- **実行主体**: メインエージェント単独。スクリプトの大半は移植で、分けると受け渡しの手間のほうが大きい。
- `steps` の順に、[committing](../maintenance/plugin/skills/committing/SKILL.md) の手順でコミットする。`skills/` の変更は、サブモジュール → アンブレラのポインタの 2 段階。push はしない。

## 計画との差分

- `update-skill` と `update-template-docs` は 1 コミットにした（`skills/` の `3dd369b`）。索引の検査が `skills/plugins/` 全体のステージを求めるため。
- 共有の作業ツリーでは別の作業の途中変更がフックを止めたので、別の worktree でフックを通してコミットし、`mac` に取り込んだ。
- `_meta.json` が JSON のオブジェクトでないと落ちる、前からの不具合も直した。

## 報告事項

- [x] 上流の `/improve` は 0.51 から `/review` を実行するだけになり、旧 `pr_code_suggestions` の採点設定は消えた（プラン作成時）。このリポジトリは 0.51.0 のイメージを使うが、`.pr_agent.toml` に該当の設定は無い → ユーザーに報告
- [x] `.github/workflows/pr-agent.yml` のコメントにあるツール一覧の URL（`https://docs.pr-agent.ai/tools/`）は 404 になった。今は `https://docs.pr-agent.ai/commands/`（プラン作成時） → ユーザーに報告
- [x] `.secretlintrc.json` の既存の `/ghp_x+/` は前後を固定していないので、`ghp_x` で始まる本物のトークンを見逃す（プランレビュー） → ユーザーに報告

## 完了記録

- できたこと: `pr-agent-docs` が上流の新しい構成から取得できる。スナップショットは 43 ページと索引で、消えた 14 件は削除した。`writing-skill-web` の実例の記述も直した。
- 確認: テスト 12 件、配置先での `--force`・再実行・`gh` 無しの動作、コミット時のフック。
- 報告事項は 3 件ともユーザーに報告する。残る作業は `pr-agent.yml` のコメントの URL と、`/ghp_x+/` の前後の固定の 2 つで、どちらも 1 行の修正。
