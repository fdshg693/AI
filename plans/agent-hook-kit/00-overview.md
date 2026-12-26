---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  01-research-contracts-and-design: done
  02-core-claude-codex: done
  03-bundler-and-cli: done
  04-more-agents: done
  05-dogfood-this-repo: done
  06-docs-and-release: done
  07-dogfood-external: todo
  99-wrap-up: todo
---

# フック開発キット（agent-hook-kit）実装プラン - 概要

## 要件

- フックを作るための道具（型・ツール差の吸収・ビルド・テスト）を、専用パッケージ `agent-hook-kit`（仮称）として `agent-tooling` から切り離す。`agent-tooling` は、このリポジトリが配布するフックの中身だけを持つ利用者側になる。
- イベントと応答に型を付け、エディタと型検査でフックの誤りに気づけるようにする。
- ツールごとの生 JSON と共通の型との変換をサブパッケージに分け、同じフックの本体を 1 回書けば複数のツールで動くようにする。
- 別のリポジトリでも、パッケージを入れるだけで一からフックを作れるようにする。このリポジトリでの改修・追加と、ユーザーによる別リポジトリでの試用の、2 回のドッグフードで確かめる。
- 対象外: 既存フック全部の移行、TypeScript 版の SDK、Cline 対応（stdin JSON の command hook が無い）、PyPI での公開、配置・登録の再実装（`skill-tools hooks` を使う）。

## 現状の問題（調査済み）

- `adapters/` の 27 ファイルが、それぞれ標準入力の JSON を読む処理を持ち、例外時の素通しとツール別の出力 JSON の組み立ても個別に書いている。`nested_agents_md` は Claude Code・Codex・Cursor の 3 版の骨格がほぼ同じで、違うのはフィールド名・既定で読まれる範囲・出力の形だけ。
- ペイロードは素の `dict` で、キーの綴りやイベントに無い応答の誤りは動かすまで分からない。
- ビルダー（`agent_tooling/hooks/build/`）は import 元を `agent_tooling` に、パスを `agent-compat/hooks/agent-tooling/` に固定しており、別のリポジトリでは使えない。
- `skill-tools hooks install` は、`repo-hooks.yaml` と `catalog.json` を持つ任意のリポジトリから入れられる。同じ形のカタログを出せば、配置と登録は作り直さなくてよい。

## 完成形

```text
agent-hook-kit（道具。agent-compat/hooks/agent-hook-kit/）
  共通の型・実行部 ← claude / codex / cursor / antigravity / copilot / kilo（生 JSON ⇄ 共通の型）
  ビルド（1 ファイルにまとめる・カタログを出す）、テスト補助、CLI
        ▲ 使う                                  ▲ 使う
agent-tooling（このリポジトリが配るフック）      別のリポジトリのフック
        └──────── catalog.json ────────┬────────┘
                         skill-tools hooks install
```

依存の向きは「フック → キット」の一方向。キットは `agent-tooling` も `skill-tools` も import しない。

## 実装ステップ

1. [01-research-contracts-and-design.md](01-research-contracts-and-design.md) — 6 ツールの契約の対応表、既存ライブラリの調査、試作による API とビルド方式の決定
2. [02-core-claude-codex.md](02-core-claude-codex.md) — 共通の型・実行部と、Claude Code・Codex の変換、テスト補助
3. [03-bundler-and-cli.md](03-bundler-and-cli.md) — ビルダーをキットへ移して汎用化し、CLI を付ける
4. [04-more-agents.md](04-more-agents.md) — Cursor・Antigravity・Copilot・Kilo の変換
5. [05-dogfood-this-repo.md](05-dogfood-this-repo.md) — `nested_agents_md` の改修と、新しいフックの追加
6. [06-docs-and-release.md](06-docs-and-release.md) — 使い方スキル・文書・タグでの配布
7. [07-dogfood-external.md](07-dogfood-external.md) — ユーザーが別のリポジトリで試し、結果を反映
8. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## 主要な決定事項

| 決定                                                                                                           | 理由                                                                                                                                                                                |
| -------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 つの配布パッケージの中に、ツール別のサブパッケージを置く（配布物は分けない）                                 | 変換は薄く、版を別々に上げると共通の型とずれる。使わないツールの分は、ビルド時に import されないので成果物に入らない                                                                |
| 言語は Python、実行時の依存は標準ライブラリだけ                                                                | 既存のフックと同じ。フックは呼び出しのたびに起動するので、速さと配置の単純さを優先する。Kilo だけは TS が必須なので、共通の薄い橋渡しをキットが持つ                                 |
| 既存のライブラリは使わず自作する                                                                               | Step 1 の調査で、6 ツールと、依存なしの 1 ファイル化を満たすものが無かった                                                                                                          |
| フックに入る部分は Python 3.9 以上、ビルドと CLI は 3.11 以上                                                  | 登録は `python3` で起動し、macOS では 3.9.6 になりうる                                                                                                                              |
| キットは uv workspace のメンバーにせず、`agent-tooling` から `path` で参照する                                 | アンブレラと、`agent-compat` だけの clone の両方で解決できるのがこの形だけだった                                                                                                    |
| 配るフックは、キットを含めて 1 ファイルにまとめる                                                              | 配布先にキットを入れさせない。今の配布の形と `skill-tools` の契約も変わらない                                                                                                       |
| 共通の型は、複数のツールで意味が揃うものだけにする。ツール固有の値は、型付きの生ペイロードから取れるようにする | 全ツールの和集合にすると、どこで何が使えるか分からなくなる                                                                                                                          |
| ツールが対応しない応答は黙って捨てない。拒否を表せない組み合わせは、ビルド時にエラーにする                     | 「止めたつもりで止まっていない」が最も危険。ツールごとに可否が違う（例: `ask` を返すと、Codex と Cursor では確認されずに実行される。終了コード 2 は、Antigravity では素通しになる） |
| 例外が起きたときは素通しを既定にし、拒否が目的のフックだけが「失敗したら止める」を選べる                       | 既存フックの方針と同じ。Antigravity の `PreToolUse` のように、素通しでも出力が必須のツールは変換側が面倒を見る                                                                      |
| ビルダーの移設は、生成物のバイト一致で確かめる                                                                 | 挙動を変えない移動と、書き方の変更を分けて検証できる                                                                                                                                |
| 既存フックの移行は `nested_agents_md` だけにし、残りは試用の後に別のプランで決める                             | API が固まる前に全部移すと、変更のたびに全フックを直すことになる                                                                                                                    |

## ユーザーへの確認事項と回答

未回答の間は既定で進める。1・2・4 は Step 6 の公開前に確定した。

| #   | 確認事項                   | 既定                                                                                                       | 回答                       |
| --- | -------------------------- | ---------------------------------------------------------------------------------------------------------- | -------------------------- |
| 1   | パッケージ名               | `agent-hook-kit`（2026-12-26 時点で PyPI に同名なし。`agent-hooks`・`cchooks` は使われている）             | 既定のとおり（2026-12-26） |
| 2   | 配布方法                   | 公開リポジトリ AI-agent-compat の git タグから入れる。PyPI は試用の結果を見てから                          | 既定のとおり（2026-12-26） |
| 3   | このリポジトリで足すフック | 生成物への直接編集を止める `protect_generated`（Step 5）。既存の複数ツール向けフックに無い「拒否」を試せる | 未回答                     |
| 4   | サブパッケージの形         | 1 つの配布物の中の `agent_hook_kit.claude`・`.codex` など（ツールごとに別々の配布物にはしない）            | 既定のとおり（2026-12-26） |

## 変更/新規ファイル一覧

### 新規

- `agent-compat/hooks/agent-hook-kit/`（パッケージ・テスト・`README.md`・`AGENTS.md`・`CHANGELOG.md`・`justfile`）
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/protect_generated/` と、そのフックの本体
- `agent-compat/_plugin/agent-compat-tools/skills/agent-hook-kit-cli/`
- `experiments/cases/<ケース名>/`（Step 7）

### 変更

- `agent-compat/hooks/agent-tooling/`（`build/`・`nested_agents_md`・`pyproject.toml`・`justfile`・`tests/`・`AGENTS.md`・生成物）
- `agent-compat/` の `README.md`・`AGENTS.md`・`hooks/README.md`、`_plugin/agent-compat-tools/README.md`
- `.agents/protect-generated.json`（アンブレラと `agent-compat`。新規）
- `pyproject.toml`（workspace の `exclude`）と `uv.lock`、`maintenance/lefthook/submodule.yml`、`maintenance/auto-refactor/scope.toml`、`maintenance/skill-risk/dogfood.yaml`、`registry/repo-tools.yaml`・`registry/device-setup.yaml`、`.claude/skill-tools.hooks.example.yaml`
- `maintenance/docs/hook-distribution.md`・`repo-layout.md`・`uv-workspace.md`

## ルール更新ポイント

- `agent-compat/hooks/agent-hook-kit/AGENTS.md`（Step 2 で新規、3・4 で追記）、`agent-tooling` の `AGENTS.md` と `agent_tooling/hooks/AGENTS.md`（Step 3・5）、`agent-compat/AGENTS.md` の責務（Step 2）、`maintenance/docs/hook-distribution.md`（Step 3・6）。内容は各ステップを参照。

## 進め方

- **実行主体**: メインのエージェントが `steps` の順に進める。Step 7 の試用はユーザーが行い、エージェントは準備と反映をする。
- `agent-compat/` と `experiments/` はサブモジュールなので、1 つの作業単位を「サブモジュールでコミット → アンブレラでポインタを更新」の 2 段階でコミットする。
- push・タグ・リリース・グローバルへのフックの導入は、その都度ユーザーの了承を得てから行う。
