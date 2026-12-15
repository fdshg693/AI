---
type: Plan Step
status: implementing-done
---

# Step 1: `agentflow --version`

## やること

`agentflow --version` で `agentflow <pyproject.toml の version>` を 1 行だけ出し、終了コード 0 で終える。今は「不明なワークフロー」として終了コード 2 になる。

## 読むべきファイル・実行推奨Grep

**契約と既存の実装を確認するため（優先度: 高）**

- 読む: `maintenance/docs/tool-conventions.md` の「`--version` 契約」 — 設定・`.env` を読まない、標準エラーに出さない
- 読む: `tools/textgraph/textgraph/cli.py` の `tool_version()` — `pyproject.toml` から版数を読む形
- 読む: `maintenance/scripts/tests/test_registered_cli_versions.py` — 登録後に自動で検査される内容

**変更箇所を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/cli.py`、`test_cli.py` — 第 1 引数の振り分けとテストの書き方
- 読む: `workflow/agentflow/src/agentflow/common/paths.py` — `pyproject.toml` のある場所を指す `AGENTFLOW_ROOT`

## 触るファイル

- 変更: `workflow/agentflow/src/agentflow/cli.py` — `--version` の分岐と USAGE・docstring の 1 行
- 変更: `workflow/agentflow/src/agentflow/test_cli.py` — 出力 1 行・終了コード 0・設定が無くても動くことのテスト
- 変更: `workflow/agentflow/AGENTS.md` — `cli.py` の説明にあるサブコマンドの列挙に足す

## 決定事項・注意点／落とし穴

| 決定                                                                                 | 理由                                                                                                                                        |
| ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| 版数は `AGENTFLOW_ROOT / "pyproject.toml"` から読み、`importlib.metadata` は使わない | editable インストールのメタデータはインストール時のままで、自動バンプの後に食い違う。agentflow は editable インストールだけを対象にしている |
| `RESERVED_NAMES` には足さない                                                        | 予約語はワークフロー名との衝突を防ぐもので、`-` 始まりの名前は `help` の `-h` / `--help` と同じ扱いでよい                                   |

- `agentflow <workflow> --help` は設定ファイルが無いと失敗する（パーサの既定値を設定から作るため）。このステップでは直さず、Step3 のスキルに前提として書く。

## ルール更新ポイント

なし（既存の規約に合わせる変更）。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 1 項目。`uv run pytest workflow/agentflow` が通ったら `workflow/` でコミットする。アンブレラのポインタ更新は Step2 のコミットに含める。
