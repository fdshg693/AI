---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  fix-skills: done
  fix-infra: done
  fix-site: done
  fix-umbrella: done
  add-hook: done
  wrap-up: paused
---

# コミット時の URL 検査と、既存の切れた URL の修正 実装プラン

`textgraph urls`（`tools/textgraph`、2026-12-27 に完成）を、このリポジトリのコミットに組み込む。先に待つ作業は無い。

## やること

- **fix-skills・fix-infra・fix-site・fix-umbrella**: いま切れている URL を、リポジトリごとに直す。直せないものと、わざと書いているものは `ignore_urls` で外す。fix-umbrella では `docs/` を直し、サブモジュールのポインタもまとめて進める。
- **add-hook**: コミットで新しく入った URL が切れていたら、コミットを止める。アンブレラと全サブモジュールが対象。

### 今の状態（2026-12-27 に確認）

- **ローカルリンク**: 対応は要らない。`text-links-check` が、全リポジトリのコミット（`textgraph check --staged`）と CI（全文書）で既に動いている。フックはこの端末の全 10 リポジトリに入っていて、`just text-links` の結果は 0 件。
- **URL**: 検査は無い。`output/` を除く 826 件を試作のスクリプトで調べ、下の表の切れが見つかった。

| リポジトリ     | 場所                                                                                                           | URL                                                       | 直し方                                                                                                                                          |
| -------------- | -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `skills`       | `plugins/ai-tools-knowledge/skills/codex-memory/SKILL.md:62`・`references/agents-md-and-memories.md:3`・`:153` | `developers.openai.com/codex/agents-md`                   | `developers.openai.com/codex/guides/agents-md`（転送先は `learn.chatgpt.com/docs/agent-configuration/agents-md`）                               |
| `skills`       | `plugins/ai-tools-knowledge/skills/copilot-writing-plugins/references/components.md:66`                        | `docs.github.com/…/agents/about-hooks-for-github-copilot` | `docs.github.com/en/copilot/concepts/customizations/hooks`                                                                                      |
| `skills`       | `plugins/ai-tools-knowledge/skills/ai-chat-apps/chatgpt.md:259`                                                | `help.openai.com/…/11794368-chatgpt-agent-release-notes`  | 後継を探し、無ければリンクを消す。隣の `11752874-chatgpt-agent` も別の記事（`20001275-agentic-tools-in-chatgpt`）へ転送されるので、一緒に見直す |
| `skills`       | `plugins/topics/skills/openrouter-docs/references/models-pricing-benchmarks.md:128`                            | `designarena.org`（名前解決できない）                     | `designarena.ai` は `intelligence.ai` へ転送される。同じサービスかを確かめて直す                                                                |
| `skills`       | `plugins/ai-tools-knowledge/skills/antigravity-docs/docs_url_map.md`（77 件）                                  | `antigravity.google/assets/docs/**`                       | `ignore_urls`。「廃止済み。使わない」と断って残した記録                                                                                         |
| `skills`       | `plugins/coding/skills/review/README.md:48`                                                                    | `github.com/OWNER/REPO/pull/123`                          | `ignore_urls`。架空の例                                                                                                                         |
| `infra`        | `ai-logs/references.md:38`                                                                                     | `docs.oodle.ai/ai-agent-observability/codex`              | 候補は `docs.oodle.ai/ai-cost-management/codex.md`。本文が説明するイベント種別が載っているかを確かめる                                          |
| アンブレラ     | `docs/topics/browser-automation/browser-handoff.md:92`                                                         | `getautonoma.com/blog/how-to-test-google-oauth-login`     | 後継を探し、無ければ消す。残りの 2 つの出典で本文の説明を支えられるかも見る                                                                     |
| `infra`        | `AGENTS.md:15`                                                                                                 | `github.com/fdshg693/aws-conventions`                     | `ignore_urls`。`site` と同じ                                                                                                                    |
| `site`         | `AGENTS.md:10`                                                                                                 | `github.com/fdshg693/aws-conventions`                     | `ignore_urls`。private なので、いつも 404 になる                                                                                                |
| `agent-compat` | `_plugin/agent-compat-tools/skills/agent-live-cli/SKILL.md:80`                                                 | `AI-agent-compat/blob/main/sessions/agent-live/README.md` | 直さない。作業ブランチにはあり、`textgraph urls` は手元の一覧で問題なしと判定する                                                               |
| `workflow`     | `_plugin/workflow-tools/skills/agentflow-cli/SKILL.md:42`・`:64`（3 件）                                       | `AI-workflow/blob/main/agentflow-workflows/…`             | 同上                                                                                                                                            |

429（58 件。ほとんどが `support.google.com`）・403・タイムアウトは、切れているか分からない。このプランでは直さない。

## 読むべきファイル・実行推奨Grep

**`textgraph urls` の仕様を確かめるため（優先度: 高）**

- 読む: `tools/textgraph/README.md` の `urls` と「設定」

**既存のリンク検査に形をそろえるため（優先度: 高）**

- 読む: `maintenance/scripts/check/check_text_links.py` と `maintenance/scripts/tests/test_check_text_links.py`
- 読む: `maintenance/scripts/check/scan_staged_secrets.py` と、`maintenance/scripts/justfile` の `scan-staged-secrets` — lefthook の単独のジョブが `--origin` を受け取る形
- 読む: `maintenance/scripts/tests/real_hooks.py` の `case_text_links`

**止まったときの案内をそろえるため（優先度: 中）**

- 読む: `maintenance/plugin/skills/committing/scripts/commit.py` の `_REMEDIATIONS`（前から順に、抜粋の本文にも当たる）と `format_report`（成功したコミットではフックの出力を出さない）
- 読む: `maintenance/docs/lefthook-automation.md` の「ジョブを増やさず `precommit` へ足す」という方針と、フックにしない例外
- Grep: `text-links`（`maintenance/`・`justfile`・`.github/`）— 説明を並べて足す場所

## 触るファイル

### 新規

- `maintenance/scripts/check/check_text_urls.py`・`maintenance/scripts/tests/test_check_text_urls.py`

### 変更（fix-*）

- 上の表の文書のうち、直すと書いたもの
- `skills/.textgraph.toml` — `ignore_urls` を足す
- `site/.textgraph.toml`・`infra/.textgraph.toml` — `ignore_urls` を書く（無ければ新規）

### 変更（add-hook）

- `lefthook.yml`・`maintenance/lefthook/submodule.yml` — `check` の後に、単独の段としてジョブを足す
- `maintenance/scripts/justfile`・`justfile` — フック用のレシピと、手で動かす `text-urls`
- `maintenance/scripts/tests/real_hooks.py` — 実際のフックで確かめるケース
- `.github/workflows/umbrella-check.yml` — 新しいテストファイルを、実行する一覧に足す
- `maintenance/plugin/skills/committing/scripts/commit.py`・`maintenance/plugin/skills/committing/SKILL.md`
- `maintenance/docs/lefthook-automation.md`・`maintenance/scripts/AGENTS.md`

## 決定事項・注意点

| 決定                                                                                                                               | 理由                                                                                                                                                                       |
| ---------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コミットを止めるのは、切れと判定したときだけ。オフライン・時間切れ・403・429 などは警告                                            | ネットワークや相手の都合で、全員のコミットを止めないため                                                                                                                   |
| textgraph が動かなかったとき（`tools` が未取得、編集途中の構文エラーなど）も警告だけ                                               | `text-links-check` と同じ。フックは `tools` の作業ツリーのコードを動かすので、書きかけで止めない                                                                           |
| `precommit check` の task にせず、`check` の後に動く lefthook の単独の段にする                                                     | secretlint が通ってから外へ送るため。並列にすると、トークンを含む URL が、止められる前に送られる。単独なら `LEFTHOOK_EXCLUDE` でこれだけを外せる                           |
| コミットするリポジトリは `--origin` で受け取る                                                                                     | `PRECOMMIT_ORIGIN` は `precommit` のプロセスの中でだけ設定される。`check_text_links.py` の分岐を写すと、フックでも全文書を調べてしまう                                     |
| 警告は、成功したコミットでも `commit.py` の報告に出す                                                                              | 今のままだと、確かめられなかったことがエージェントに伝わらない                                                                                                             |
| ジョブの `glob` は、textgraph が読む文書（`.md`・`.mdc`・`.txt`・`.rst`）に絞り、拡張子ごとに `*.md` と `**/*.md` の両方の形で書く | 既存のジョブと同じ書き方。URL が増えるのは文書を変えたときだけなので、削除だけのコミットを lefthook が飛ばしても漏れない                                                   |
| フックでは `--time-limit 20` を渡す                                                                                                | 1 回のコミットで増える URL は普通は数件。外部の文書をまとめて足したときに、長く待たせない                                                                                  |
| CI の PR のチェックには入れない                                                                                                    | 外部のサイトの都合で、関係の無い PR が落ちるため（[ci-policy](../maintenance/docs/ci-policy.md)）。後から切れた URL は `just text-urls` で調べる。定期実行は要望が出てから |
| fix-* を add-hook より先にする                                                                                                     | フックは新しい URL しか見ないので順序は必須でないが、別のリポジトリへ文書を移したときや、除外すべき URL を少し書き換えたときに止まるのを避けられる                         |

- `ignore_urls` を書いた `.textgraph.toml` は、古い textgraph では「未知のキー」で止まる。`uv tool install --editable` なら作業ツリーに追従するが、`textgraph-git` で入れた端末は入れ直しが要る。アンブレラのポインタは、`tools` と `skills`・`site`・`infra` を同じコミットで進める。CI の `text-links` が、記録されたコミットの組み合わせで動くため。
- 検査スクリプトは、`check_text_links.py` と同じ環境変数の扱いにする（`GIT_INDEX_FILE` を残し、`-P` を付ける）。2 つで同じ処理になる部分は、写さずに共有する。
- `textgraph` を呼ぶ外側のタイムアウトは `--time-limit` より長くする（`check_text_links.py` は 60 秒）。短いと、見つけた切れも失われる。
- `_REMEDIATIONS` の新しい項目は `text-links-check` の近くの先頭側に置く。URL に含まれる語で、別の案内に当たらないようにするため。
- URL を差し替えるときは、開けるだけでなく、本文の説明が新しいページに書いてあるかを読んで確かめる。
- 行番号は 2026-12-27 のもの。着手するときに `textgraph urls` で一覧を取り直す。

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`（add-hook）: 自動でやることの一覧に 1 項目と、「止まったときの対処」の表に 1 行。止める条件と警告だけの条件、一時的に外す方法を書く。`precommit` に足す方針の例外として、ネットワークを使う検査を単独の段にする理由も書く。
- `maintenance/scripts/AGENTS.md`（add-hook）: `check/` の説明に `check_text_urls.py` を足す。
- `maintenance/plugin/skills/committing/SKILL.md`（add-hook）: 検査の一覧と対処の表。`meta.version` を上げる。

## 進め方

- **実行主体**: メインエージェントが add-hook とアンブレラのコミットを行い、fix-* の URL の調査と修正はサブエージェントに任せる（ユーザーの指示。触るファイルが重ならないので並行して進める）。
- fix-* は 1 項目が 1 コミット。`SKILL.md` を変えたら `meta.version` を上げる。アンブレラのポインタは fix-umbrella でまとめて進める。
- add-hook の検証:
  - `maintenance/scripts` の新しいテスト。外部のネットワークは使わず、`textgraph` の呼び出しを差し替えて、切れ・警告・起動の失敗を確かめる。
  - `real_hooks.py` の新しいケース。検証用の clone は `origin` がローカルのパスなので、GitHub の形の URL に変えてから、そのリポジトリ自身の `main` に無いパスを書く（HTTP を使わずに切れと決まる）。
  - サブモジュールとアンブレラの両方で、文書を変えないコミットではジョブが飛ばされ、文書だけを変えたコミットでは数秒で終わること。

## 報告事項

- fix-*: `skills` `8847814`・`infra` `cc39121`・`site` `8fa9a53`。後継が見つからなかった `getautonoma.com` は、Google の開発者向けの告知に差し替えた。出典が無くなった「IP/タイミングなど複数シグナルで判定」の記述は消した。
- 未確認: `browser-handoff.md` の `support.google.com/chrome/thread/224353947` は 429 で開けず、本文を支えているか確かめていない。
- 残した切れ: `upstream-docs-sync` の写しと `output/chatgpt-index.md` に、廃止された ChatGPT agent のリリースノートの URL がある。どちらも取得した写しなので直していない。
- `web-lookup` の `tav` は、`TAVILY_API_KEY` が無効で使えない。`available` は使えると表示する。
- add-hook: ラッパーの案内は、ジョブ名ではなくエラー文で判定する。ほかのジョブの失敗でも、抜粋に `check new URLs (skip)` が載るため。
- add-hook: ラッパーが lefthook に渡す `LEFTHOOK_OUTPUT` に `execution`・`execution_out` を足した。新しい lefthook で、成功したジョブの警告が消えないようにするため。手元の 2.1.9 でしか確かめていない。

## 完了記録

- 2026-12-27 完了。add-hook とポインタの更新は `99e2f26`。
- 検証: `real_hooks.py` の全 31 ケース、`maintenance/scripts` の pytest（614 件成功、1 件スキップ）、ラッパーの `--self-test`。その後に直したラッパーの案内は、`text_urls`・`wrapper_dirty_submodule` と `--self-test` だけを流し直した。
- 報告事項の行き先: 別のプランに移すものは無い。`TAVILY_API_KEY` の更新と、開けなかった出典の確認はユーザーに報告する。
- プランの削除は、ユーザーの返事を待つ。
