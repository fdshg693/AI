---
type: Plan Step
status: implementing-done
---

# Step 5: ツールを他リポジトリから直接直せるようにする

## やること

ツール（`repo-tools.yaml` の CLI）は、スキル・フックと違って他リポジトリにコピーされない。19 件は `uv tool install --editable <path>` で source の clone をそのまま実行しており、残り（`pnpm add -g .` など）は source から作ったものを入れている。したがって「書き戻し」ではなく、他リポジトリで作業中のエージェントが source の clone のツールを直接直し、必要なら入れ直せるようにする。

- `skill-tools tools list --json` に `editable`（直したら即反映されるか）を足す。判定は install コマンドに `--editable` が含まれるか。
- `skill-tools tools reinstall <name>...` を足す（`tools install` と同じコマンドを実行するが、名前の指定を必須にし、editable のものは「入れ直しは不要」と出して飛ばす。`--force` で実行）。
- 直す場所は `tools list` が既に絶対パスで出しているので、新しい「場所を出す」コマンドは作らない。

## 読むべきファイル・実行推奨Grep

**既存のツール系コマンドを確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/tools_cmd.py` — `tools list`／`tools install` の実装、`--json` の形、source ルートでのコマンド実行
- 読む: `tools/skill-tools/skill_tools/repo_tools/` — `repo-tools.yaml` の読み込みとエントリの形
- 読む: `registry/repo-tools.yaml` — install コマンドの実際の種類（`uv tool install --editable`、`pnpm add -g .`、`pnpm install && pnpm build && pnpm add -g .`）

**テストの組み立てを確認するため（優先度: 中）**

- 読む: `tools/skill-tools/tests/test_cli_tools.py`・`tools/skill-tools/tests/test_repo_tools.py`

## 触るファイル

- 変更: `tools/skill-tools/skill_tools/cli/tools_cmd.py` — `--json` の `editable`、`reinstall` の登録と実装
- 変更: `tools/skill-tools/pyproject.toml`・`tools/skill-tools/CHANGELOG.md` — 版と見出し
- 変更: `tools/skill-tools/tests/test_cli_tools.py` — `editable` の判定、`reinstall` が editable を飛ばすこと・`--force`・名前必須

## 決定事項

| 決定                                                                                 | 理由                                                                                                                                                      |
| ------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ツールには `upstream` を作らず、source を直接直す流れにする                          | 他リポジトリにツールのコピーが無く、書き戻す元が存在しない。editable なら直した時点で反映される                                                           |
| `editable` は install コマンドの文字列から判定し、`repo-tools.yaml` にキーを足さない | `repo-tools.yaml` は skills-site・tool-release など他の読み手がいる SSOT で、キーを増やす影響が広い。判定が外れても「入れ直しが要るか」の案内がずれるだけ |
| `pnpm add -g .` は editable ではない扱いにする                                       | pnpm がグローバルにリンクするかコピーするかは版で異なり、ビルドが要るものもある。入れ直しを勧める側に倒す                                                 |

## 注意点・落とし穴

- 他リポジトリから AI リポジトリのツールを直すと、そのツールを使う全プロジェクトにすぐ効く（editable）。テストは source 側で `uv run pytest <tool>/tests` を回すよう Step 6 のスキルに書く。
- ツールはサブモジュール（`tools/`・`agent-compat/`・`workflow/`）の中にある。コミット先の案内は Step 1 と同じ「書いたファイルの git リポジトリを出す」仕組みを `reinstall` の出力にも付ける（直したかどうかは skill-tools には分からないので、`git status --short <path>` の結果を出すだけ）。

## ルール更新ポイント

- このステップでは無し（Step 6）。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「`editable` と `reinstall`（版・CHANGELOG を含む）」の 1 項目・1 コミット。

## 実行中に判明した変更

- `tools reinstall` に `--dry-run` を足した（`tools install` と揃える）。`git status --short` はツールのパスが属するリポジトリのルートから実行し、パスをルートからの相対で出す（[progress](progress/05-implementation-notes.md)）
