---
type: Plan Step
---

# Step 5: このリポジトリの日常作業に繋ぐ

## やること

コミットのたびに `check --staged` が、CI で全リポジトリの `check` が走るようにする。エージェントにスキルが見えるようにする。

## 読むべきファイル・実行推奨Grep

**検査の足し方を確認するため（優先度: 高）**

- 読む: `maintenance/scripts/precommit/__main__.py` の `CHECK_TASKS`、`maintenance/scripts/check/check_plans.py` — 外部スクリプトを呼ぶ検査の先例
- 読む: `maintenance/lefthook/submodule.yml` — サブモジュールのコミットでも同じ `precommit-check` が走る
- 読む: `maintenance/docs/lefthook-automation.md` — フックに入れるものの方針

**試験の書き方を確認するため（優先度: 中）**

- 読む: `maintenance/scripts/tests/test_check_plans.py`、`tests/real_hooks.py`

## 触るファイル

- 新規: `maintenance/scripts/check/check_text_links.py`、`maintenance/scripts/tests/test_check_text_links.py`
- 変更: `maintenance/scripts/precommit/__main__.py`（検査 `text-links-check`）、`maintenance/scripts/justfile`、`maintenance/scripts/AGENTS.md`
- 変更: ルートの `justfile` — `just text-links *args`。`links-*` は Junction 用なので名前を分ける
- 変更: `.github/workflows/umbrella-check.yml` — 全体の検査と、新しいテスト
- 変更: `.textgraph.toml`、新規: `templates/`・`experiments/` の `.textgraph.toml` — 今ある 7 件の意図的なリンクと、CI でだけ切れる `.cline/`（`../_umbrella/**` は Step 1 の gitignore 判定で `external` になるので要らない）
- 変更: `maintenance/docs/repo-ssot-pattern.md`、`mcps/dynamic_prompt/TOOLS.md`、`docs/topics/browser-automation/delegation.md`、`skills/plugins/` の `writing-skill-web/web-patterns-reference.md`・`writing-skill/skills-reference.md`・`writing-subagents/subagent.md`・`okf-spec/SUMMARY.md` — 今ある見出しリンクの切れ 12 件（Step 3 で全部本物と確認済み）
- 変更: `skill-tools.example.yaml` — `install_skills` に `tools/_plugin/my-tools/skills/textgraph/SKILL.md`
- 変更: `maintenance/docs/lefthook-automation.md`、`maintenance/plugin/skills/committing/SKILL.md`
- 削除: `maintenance/scripts/reorg/check_links.py` — 同じ目的の旧スクリプト

## 決定事項・注意点／落とし穴

- **pre-commit では `check --staged` を、コミット中のリポジトリにだけ**実行する。どのファイルの削除でも切れうるので、ファイルの種類で絞らず毎回走らせる。
- **切れはコミットを止め、ツールの故障は警告だけにする**。構文エラーや例外でも Python は終了コード 1 を返すので、終了コードでは分けない。`check --staged --json` を呼び、stdout が正しい JSON で `findings` があるときだけ切れとみなす。検査は `tools/` の作業ツリーにあるコードで動く。ほかのエージェントが textgraph を編集している間に、全員のコミットを止めないため。CI ではどちらも止める。
- **`tools` が無い環境**（サブモジュール未取得）では、警告して通す。
- 実行は `sys.executable -m textgraph` に `PYTHONPATH`（`tools/textgraph` の絶対パス。cwd はコミット中のリポジトリになるため）を付ける。日本語のパスを出すので、`check_plans.py` と同じく `-X utf8` と UTF-8 での読み取りを指定する。依存が無いので追加のインストールは要らず、グローバルに入れた古い版を使ってしまうことも無い。
- コミット中のリポジトリへの `GIT_INDEX_FILE` は引き継ぐ。`check_plans.py` のように `clean_env()` を使うと、`git commit -- <path>` で別の index を見てしまう。
- **リポジトリをまたぐ切れの扱い**: サブモジュールの中の移動でアンブレラの文書が切れたら、ポインタ更新のコミットで止まるので、同じコミットで文書を直す。逆に、アンブレラの移動でサブモジュールの文書が切れるのはコミットでは止まらず、CI の `check --recurse-submodules` が見つける。
- **CI は差分ではなく全体**を見る。手元だけにある生成物や Junction は CI に無いので、Step 1 の gitignore 判定と上の `ignore_targets` を入れて 0 件にしてから繋ぐ。0 件から始まるので全体で足り、浅い checkout のままでよい。
- 今ある 7 件は、書き手の意図した架空リンク。`ignore_targets` で外し、文書は直さない。`plans/references/` はテンプレートから配られたもので、アンブレラの `exclude` もファイル全体から `ignore_targets`（`article-domain`・`pagination`）に狭める。
- `impact --staged` はフックで出さない。毎回出る助言は読まれなくなる。スキルから使う。
- `skill-tools.yaml` は端末ごとの設定なので、example を変えても各端末には入らない。この端末では `skill-tools.yaml` にも足して `skill-tools skills sync` し、ほかの端末は報告事項に書く。`skills sync` は一覧に無い管理中のスキルを消すので、先に `--dry-run` で確かめる。

## 実行中に判明した変更

- アンブレラの `check --staged` は `tools/textgraph/textgraph/snapshot.py` を直して 2.1 秒から 0.7 秒に縮めた（同じサブモジュールのコミットを 2 回読まない、`diff-files` にサブモジュールの中を調べさせない、git の起動を減らして並べる）。
- `text-links-check` はフックの外では `check --recurse-submodules` を実行する。CI と `just text-links` はこれを使う。
- 失敗時の案内を出すため `committing/scripts/commit.py` に、本物のフックでの確認のため `tests/real_hooks.py` に、それぞれ 1 項目足した。

## 中断メモ

- **済んだこと**: 作業単位のすべてと、フック・CI・スキルへの接続（アンブレラは `9f71b37` まで、`tools` は `6ec2595` まで）
- **残り**: 実際のコミット 20 回分の確認（[progress/05-dogfood.md](progress/05-dogfood.md)）
- **次にやること**: コミットが止まったら、その場で表に足す。20 回に届いたら、誤検出が無いことを確かめて Step 99 に進む
- **再開条件**: 全リポジトリの合計で 20 回コミットする

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`: 検査の内容、止める条件と警告にする条件
- `maintenance/plugin/skills/committing/SKILL.md`: 失敗時の対処の表に、切れたリンクの直し方と `untracked`（`git add` し忘れ）を足す（`meta.version` も上げる）
- `maintenance/scripts/AGENTS.md`: `check/` の説明に 1 項目足し、`reorg/` の説明から `check_links.py` を消す

## 作業単位

- [x] サブモジュールの切れの解消（`templates`・`experiments`・`mcps`・`skills`。リポジトリごとに 1 コミット）
- [x] アンブレラの設定と文書の切れの解消（ポインタ更新を含む）
- [x] 検査スクリプトと pre-commit への追加、`just text-links`、文書
- [x] CI への追加と `reorg/check_links.py` の削除
- [x] スキルの配布（`skill-tools.example.yaml` と、この端末への導入）

## 進め方

- **実行主体**: メインエージェント。
- **検証**: 一時リポジトリで実際のフックを動かし、切れで止まること、ツールの故障（構文エラーを入れた textgraph）では通ることを確かめる。CI に繋ぐ前に、新しい clone で `check --recurse-submodules` が 0 件になることを確かめる。`precommit check` に増える時間を測り、2 秒以内に収める。Step 2 の時点で `check --staged` は `skills` で 1.0 秒、アンブレラで 2.6 秒（[progress/02-replay-results.md](progress/02-replay-results.md)）なので、アンブレラは短くする必要がある。
- **使ってみた結果の確認**: 繋いだ後の実際のコミット 20 回分（全リポジトリの合計）で、止まった回数・本物だった数・誤検出を `progress/05-dogfood.md` に記録する。誤検出が 1 件でもあれば直してから Step 99 に進む。20 回に届くまでは `paused` にする。
