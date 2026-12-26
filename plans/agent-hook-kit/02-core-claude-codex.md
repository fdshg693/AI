---
type: Plan Step
---

# Step 2: 共通の型・実行部と Claude Code・Codex の変換

> [01-research-contracts-and-design.md](01-research-contracts-and-design.md) の続き。API の細部は Step 1 の結果で確定させる。

## やること

`agent-hook-kit` を新設し、フックの本体を共通の型だけで書いて、Claude Code と Codex で動かせるようにする。形が近い 2 つから始め、違いの大きいツールは Step 4 で足す。

## 読むべきファイル・実行推奨Grep

**今の共通処理と差分を知るため（優先度: 高）**

- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/nested_agents_md.py` と `adapters/codex/nested_agents_md.py` — 共通の骨格と、ツール固有の部分の境目
- 読む: 同 `adapters/claude/common/runtime.py`・`hook_log.py` — UTF-8 の標準入出力（Windows の cp932 対策）、終了処理、デバッグログ
- 読む: `adapters/claude/block_large_read.py` — 拒否（終了コード 2 と標準エラー）の使い方
- Grep: `hookSpecificOutput|permissionDecision|systemMessage` を `adapters/` に — 実際に使っている応答の種類

**パッケージの作法を合わせるため（優先度: 中）**

- 読む: `maintenance/docs/uv-workspace.md`、`maintenance/docs/tool-conventions.md`、`agent-compat/logs/agent-logs/pyproject.toml`
- 読む: `agent-compat/hooks/agent-tooling/tests/test_adapters.py`・`test_codex_parity.py` — ペイロードの実例

## 触るファイル

### 新規

- `agent-compat/hooks/agent-hook-kit/pyproject.toml`・`justfile`・`README.md`・`AGENTS.md`・`CLAUDE.md`・`CHANGELOG.md`
- `agent-compat/hooks/agent-hook-kit/agent_hook_kit/` — 共通のイベントと応答の型、実行部（読み取り・分岐・出力・例外時の扱い）、`py.typed`
- 同 `agent_hook_kit/claude/`・`agent_hook_kit/codex/` — 生ペイロードの型と、共通の型との変換、対応する応答の一覧
- 同 `agent_hook_kit/testing/` — ツールとイベントを選んで生ペイロードを作り、フックを流して応答を確かめる補助
- 同 `tests/`

### 変更

- `pyproject.toml`（アンブレラ） — `members` に追加（参照方法は Step 1 の結論に従う）。`uv.lock` も更新される（CI が検査）
- `maintenance/docs/repo-layout.md` — `agent-compat/` の中身の一覧
- `agent-compat/AGENTS.md`・`agent-compat/README.md`・`agent-compat/hooks/README.md` — 責務と中身の一覧にキットを足す

## 決定事項・注意点／落とし穴

| 決定                                                                                                           | 理由                                                                                                   |
| -------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| 共通の型は変更できない dataclass、生ペイロードは `TypedDict` にする                                            | 標準ライブラリだけで型が付く。生 JSON の未知のキーは捨てずに残す                                       |
| 想定外の入力（キーの欠落・型違い・未知のイベント）は例外にせず、素通しにする                                   | ツール側の更新で利用者の作業を止めない。デバッグログには残す                                           |
| 「ファイルに触る操作」は、触るパスの一覧として共通化する。シェルからの推定は、確実なものと区別できる印を付ける | 構造化された編集と違い、シェルのコマンド文字列の解析は推定で漏れがある。拒否の根拠に使うと抜け穴になる |
| ツールごとの対応可否をデータで持ち、実行部・ビルド・文書が同じものを使う                                       | 可否の表が 3 か所でずれるのを防ぐ                                                                      |
| 型検査をテストに含め、「誤った書き方が型エラーになる」例も検査する                                             | 型安全が目的なので、型が緩んだら気づけるようにする。型検査ツールは開発用の依存に留める                 |

- 落とし穴: Copilot CLI は、リポジトリの `.claude/settings.json` のフックも実行する。今はビルダーが Claude 用の成果物に判定を入れている（`COPILOT_GUARD`）。Step 3 で引き継ぐまで、キットの Claude 用フックを実環境に置かない。
- 落とし穴: キットのモジュール名とトップレベルの名前は、1 ファイル化の衝突規則（Step 1 で決定）に最初から従わせる。

## ルール更新ポイント

- `agent-compat/hooks/agent-hook-kit/AGENTS.md`（新規）: 依存の向き、共通の型に足してよい条件、変換の書き方、標準ライブラリだけにする決まり
- `agent-compat/AGENTS.md`「このフォルダの責務」: 置くものにフック開発キット（`hooks/agent-hook-kit/`）を足す

## 作業単位

- [ ] パッケージの骨組みと、workspace・責務の記述
- [ ] 共通の型と実行部
- [ ] Claude Code の変換とテスト補助
- [ ] Codex の変換と、同じフックを両方で動かすテスト
- [ ] 型検査（正しい例・誤りの例）をテストに組み込む

## 進め方

- **実行主体**: メインのエージェント。
