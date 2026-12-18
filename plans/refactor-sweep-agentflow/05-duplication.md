---
type: Plan Step
status: implementing-done
---

# Step 5: 重複を共通化する

## やること

- カテゴリ `duplication`（jscpd 100 件。主な場所: `agent-compat/hooks/agent-tooling` 20、`tools/web-research/` の各 CLI に 4〜7 件ずつ、`workflow/agentflow/src` 7、`tools/browser` 12、`skills/plugins/cc-knowledge` 6）を共通化する。`intentional-copy` は対象外。
- 重複のまとまりごとに、メインのエージェントが**共通関数の形（名前・引数・置き場所）と置き換える箇所の表**を決めて目標文に書く。agentflow には置き換えだけをさせる。
- 共通化すると配布の単位（ツールの単体インストール・スキルの単体配布）を壊すものは直さず、`intentional-copy` 相当として扱う（collector の分類に足すかは static-analysis の方針に従う）。

## 割り当て（実績。開始時の `just analyze` は 100 件）

| 実行（slug）     | `--repo`     | 対象                                                                       | 件数 / タスク | モデル |
| ---------------- | ------------ | -------------------------------------------------------------------------- | ------------: | ------ |
| dup-agent-a      | agent-compat | agent-tooling の `core/`・scoped_rules、agent-logs                         |         8 / 3 | sonnet |
| dup-agentflow    | workflow     | `agentflow/` の 2 つの todo ワークフローの `main()`                        |         6 / 1 | sonnet |
| dup-tools-b      | tools        | `llm/aim`・`web-research/tav-cli`                                          |         4 / 2 | sonnet |
| dup-tools-a      | tools        | `skill-tools`・`vscode-profiles`                                           |         6 / 3 | terra  |
| dup-agent-b      | agent-compat | agent-tooling の notify・stop_alert                                        |         8 / 3 | terra  |
| dup-mcps         | mcps         | `dynamic_prompt` の SQLite・Firestore                                      |         2 / 1 | terra  |
| dup-skills       | skills       | `claude-code-debugging`・`review`                                          |         6 / 2 | terra  |
| （分類を変えた） | アンブレラ   | 配布の単位が違うもの同士（web-research の CLI 間、pwdo と pwq など） 58 件 |             — | —      |

## 読むべきファイル・実行推奨Grep

**共通化してよいかを確かめるため（優先度: 高）**

- 読む: `temp/static-analysis/jscpd/` の重複の組（両側の範囲）
- 読む: `maintenance/docs/static-analysis.md` の `intentional-copy` の判定、`maintenance/docs/repo-layout.md` の「置き場所の判定基準」 — 共通コードの置き場所
- 読む: `tools/web-research/*/pyproject.toml` — 各 CLI が別パッケージとして単体インストールされるか（`registry/repo-tools.yaml` の `release`）。別パッケージ間の共通化は共通パッケージへの依存を足すことになるので、足すかはユーザーに確認する
- 読む: `workflow/agentflow/AGENTS.md`「構成と依存の向き」 — cores 間の共通化は `common/` に置く

**影響範囲（優先度: 中）**

- codegraph: 共通化する関数の呼び出し元

## 触るファイル

### 変更

- 重複の両側と、新しい共通関数の置き場所（開始時に組ごとに決める）
- 共通パッケージへの依存を足す場合は `pyproject.toml` と `uv.lock`（メインのエージェントが取り込み時に直す）
- findings・`progress/05-duplication.md`（新規）

## 決定事項・注意点／落とし穴

| 決定                                                                                                               | 理由                                                                                  |
| ------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------- |
| 共通関数の形と置き場所は目標文に書き切る                                                                           | agentflow-cli スキルの「向く」（仕様まで書き切れる機械的な書き換え）                  |
| パッケージをまたぐ共通化（新しい依存を足す）はユーザーの了承を得てから。了承が無ければパッケージ内の重複だけを直す | 単体インストールの仕組み（`skill-tools tools install`）と配布の単位を変える判断になる |
| 1 実行で共通化するのは 1〜3 組まで                                                                                 | 置き換えの途中で検証が落ちる反復が続くため。Step 2 の上限より小さくする               |

- `agent-tooling` を直す実行は、Step 3 と同じく生成物の作り直しと `just hooks-update` が要る。
- 同じリポジトリ（tools）の実行は直列にする（Step 3 の注意点と同じ）。
- 複数ファイルにまたがる変更では途中の反復の検証失敗は普通（agentflow-cli スキル）。最後の反復の VERIFY を見る。`--fix-final-verify` を付け、`--max-iterations` にタスク数 + 1 以上の余裕を取る。

## ルール更新ポイント

- `maintenance/docs/static-analysis.md`: 配布の単位のために残す重複を `intentional-copy` に分類する基準を変えたら、その節を更新する

## 進め方

- **実行主体**: 組の選定・共通関数の設計はメインのエージェント（必要なら Plan サブエージェントに案を出させ、採否はメイン）。置き換えは agentflow。
- **TODO化**: 「組の選定と設計」1 TODO、割り当て表の 1 行 = 1 TODO、「トリアージ」1 TODO。

## 前の STEP からの引継ぎ

- TS/JS を対象にするときは、worktree に `node_modules` が無い。パッケージを一時フォルダに写し、メインのチェックアウトの `node_modules` をリンクして `tsc` と `node --test` を流すスクリプトを `--verify` に渡す（Step 4）。pwdo・pwq はテストが無く型検査だけなので、共通化の差分は人が読んで確かめる。

## 実行中に判明した変更

- 100 件のうち 58 件はパッケージやスキルをまたぐ重複だった。共通パッケージは足さず、jscpd の collector が `intentional-copy` に分けるようにした（基準は `maintenance/docs/static-analysis.md`「誤検知の扱い」）。web-research・browser の実行は無くなり、割り当てを組み直した。
- 残りの 42 件のうち 36 件を解消し、6 件は意図して残した。内訳・実行の比較・検証は [progress/05-duplication.md](progress/05-duplication.md)。
