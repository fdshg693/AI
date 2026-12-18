---
type: Plan Step
status: implementing-done
---

# Step 4: 未使用のコードを消す

## やること

- カテゴリ `unused`（約 130 件: knip unused-export 77・unused-type 17・unused-dependency 2、vulture 31、ruff F401/F841 6）を、確かめてから消す。誤検知は static-analysis の whitelist に足す。
- 「消してよいか」の確認（動的呼び出し・エントリポイント・テスト・他リポジトリからの import）はメインのエージェントが開始時に codegraph と Grep で行い、**消してよいと決めたものだけ**を目標文に列挙する。agentflow には削除と、それに伴う import の整理だけをさせる。
- TS（`tools/browser/pwdo`・`pwq` の knip 44 件）は検証の準備（worktree での `pnpm install`）が要る。準備できなければ TS は持ち越す。

## 割り当て（実績。開始時の `just analyze` は 133 件）

| 実行（slug）    | `--repo`                                 | 対象                                                                | 件数 / ファイル / タスク | モデル |
| --------------- | ---------------------------------------- | ------------------------------------------------------------------- | -----------------------: | ------ |
| unused-browser  | tools                                    | `browser/pwdo`・`browser/pwq`（TS）                                 |              42 / 17 / 7 | terra  |
| unused-mcps     | mcps                                     | `dynamic_prompt/`（admin-web の TS と server の Python）            |               13 / 9 / 4 | sonnet |
| unused-tools    | tools                                    | `llm/aim2`・`linear-cli`・`openrouter`（TS/JS）と Python 3 ファイル |              24 / 15 / 5 | sonnet |
| unused-workflow | workflow                                 | `agentflow/`（cline ブリッジの JS と Python）                       |               15 / 4 / 3 | terra  |
| （手で直した）  | agent-compat / skills / templates / site | 各 2〜7 件と、`tsx` の未使用の依存 2 件                             |                        — | —      |
| （誤検知）      | アンブレラ                               | vulture の whitelist と無視の一覧                                   |                        — | —      |

## 読むべきファイル・実行推奨Grep

**消してよいかを確かめるため（優先度: 高）**

- 読む: `maintenance/docs/static-analysis.md`「誤検知の扱い」 — vulture・knip は「要確認」、whitelist の書き方
- 読む: `maintenance/scripts/analysis/whitelist/` と `collectors/vulture.py` の無視リスト
- codegraph: 対象のシンボルごとに `codegraph_explore` で呼び出し元を取る。knip の unused-export はパッケージの公開 API（`package.json` の `exports`・`bin`）を確かめる
- Grep: シンボル名をアンブレラ全体で（他のサブモジュールからの import・文字列での参照・`getattr`）

**TS の検証の準備（優先度: 中）**

- 読む: `tools/browser/pwdo/package.json`・`pwq/package.json` の `scripts`（`test`・`typecheck`）、`pnpm-lock.yaml` の置き場所
- 読む: `knip` の設定（`maintenance/scripts/analysis/` の knip collector）— admin-web は `node_modules` が無いと依存の検査を飛ばす

## 触るファイル

### 変更

- 消すと決めたシンボルのファイル（開始時に確定し、目標文に列挙する）
- `maintenance/scripts/analysis/whitelist/*`（誤検知を足す。アンブレラでコミット）
- `workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py` — TS の検証プリセット（`pnpm-package` など）が要れば足す（その場合は追加の STEP として先に処理する）
- findings・`progress/04-unused.md`（新規）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                          | 理由                                                                                        |
| ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| 「消すか」の判断は agentflow にさせない                                                                                       | 判断の余地が大きく、誤って公開 API や動的に呼ばれる関数を消すと検証で見つからないことがある |
| 誤検知は whitelist に足し、コードに `# noqa`・`// knip-ignore` を足さない                                                     | static-analysis の方針                                                                      |
| unused-dependency（2 件）は `package.json`・`pyproject.toml` とロックファイルの更新を伴うので、メインのエージェントが直接直す | ロックの再生成はシェルが要る                                                                |

- ツールの公開 CLI・ライブラリとして使われる関数（`tools/` の `__init__.py` の再 export など）は、リポジトリ内に使用が無くても消さない。
- vulture の `unused-variable`（20 件）は関数の引数・`_` 付けの変更でシグネチャを変えうる。コールバックの引数は whitelist。

## ルール更新ポイント

- `maintenance/docs/static-analysis.md`「誤検知の扱い」: 今回の確認で新しい誤検知のパターン（例: CLI のエントリポイント、プラグインの登録）が見つかったら、collector の無視リストに入れるか whitelist に書くかの基準を足す

## 進め方

- **実行主体**: 確認・選定・whitelist はメインのエージェント（codegraph の調査は Explore サブエージェントに委任してよい。採否はメイン）。削除は agentflow。
- **TODO化**: 「確認と whitelist」1 TODO、割り当て表の 1 行 = 1 TODO、「トリアージ」1 TODO。

## 実行中に判明した変更

- 133 件すべてが片付いた。内訳・実行の比較・検証は [progress/04-unused.md](progress/04-unused.md)。
- knip の指摘の大半は「同じファイルの中だけで使う」ものだったので、消さずに `export` だけを外した。判断の基準は `maintenance/docs/static-analysis.md`「誤検知の扱い」に足した。
- `terra` を 2 実行・`sonnet` を 2 実行にした。agent-compat・skills・templates・site は件数が少ないので直接直した。
- TS/JS の検証プリセットは dogfood.py に足さず、`--verify` に一時コピーで流すスクリプトを渡した（プリセット化は backlog）。
