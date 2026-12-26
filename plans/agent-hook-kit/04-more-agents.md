---
type: Plan Step
---

# Step 4: Cursor・Antigravity・Copilot・Kilo の変換

> [03-bundler-and-cli.md](03-bundler-and-cli.md) の続き。

## やること

契約の違いが大きい残り 4 ツールの変換を足し、共通の型が 6 ツールで成り立つことを確かめる。

## 読むべきファイル・実行推奨Grep

**ツールごとの癖を移すため（優先度: 高）**

- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/adapters/` の `cursor/nested_agents_md.py`、`antigravity/nested_agents_md.py`、`copilot/payload.py`・`copilot/notify.py`、`kilo/nested_agents_md.py`・`.ts`
- 読む: `agent_tooling/hooks/AGENTS.md`「各ツール固有の注意」
- 読む: Step 1 の対応表（`progress/01-contracts.md`）

**Kilo の橋渡しをまとめるため（優先度: 中）**

- 読む: `adapters/kilo/*.ts` と `tests/kilo/` — TS の間で繰り返している部分（Python の探索・起動・時間切れ）

## 触るファイル

### 新規

- `agent-compat/hooks/agent-hook-kit/agent_hook_kit/cursor/`・`antigravity/`・`copilot/`・`kilo/`（Kilo は TS のひな形を含む）と、それぞれのテスト

### 変更

- 同 `agent_hook_kit/` の共通の型（必要な場合だけ）、`agent_hook_kit/testing/`、`agent_hook_kit/build/`（Kilo の 2 ファイル出力）、`README.md` の対応表
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/README.md` — Kilo の TS をひな形から作る場合の説明

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                          | 理由                                                                                               |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Antigravity で「ツール実行の前に文脈を足す」は、変換側が `PreToolUse` で貯めて `PreInvocation` で出す形に吸収する。必要な登録も変換側が導く（Step 1・3 の形） | `PreToolUse` には文脈の欄が無い。フックの作者に 2 イベントの連携を書かせると、共通化の意味が薄れる |
| 文脈が届くタイミングの違いは隠さず、対応表に書く                                                                                                              | 「実行の前に届く」と「次のモデル呼び出しで届く」は同じではない                                     |
| Kilo の TS は、キットのひな形からフックごとに 1 ファイルで生成する                                                                                            | `.kilo/plugin/` は単一ファイルが前提で、共通モジュールを import できない                           |
| Copilot の `preToolUse` は、拒否を使うフックだけが明示して選べるようにする                                                                                    | 失敗が拒否になるので、不具合がすべての操作を止める                                                 |

- 落とし穴: Copilot の camelCase 登録にはイベント名が入らない。既存の判別は推定なので、登録側でイベント名を渡せるなら（引数など）そちらを優先する。`skill-tools` の登録コマンドを変えないとできない場合は、推定のままにする。
- 落とし穴: Antigravity は `PreToolUse` に必ず `decision` を返す。例外時も含めて、無出力にしない。
- 落とし穴: 共通の型を変えたくなったら、Claude Code・Codex の側も同じコミットで直す。

## ルール更新ポイント

- `agent-compat/hooks/agent-hook-kit/AGENTS.md`: ツールを足す手順、ツール固有の癖の置き場所

## 作業単位

- [ ] Cursor
- [ ] Copilot
- [ ] Antigravity
- [ ] Kilo（TS のひな形と 2 ファイルのビルド）
- [ ] 1 つのフックを 6 ツール分ビルドして流すテストと、README の対応表

## 進め方

- **実行主体**: Cursor をメインのエージェントが先に作って型を決める。残りは互いに独立なので、サブエージェントへ分けてよい。共通の型の変更はメインだけが行う。
