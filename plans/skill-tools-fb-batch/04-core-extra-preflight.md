---
type: Plan Step
status: implementing-done
---

# Step 4: 設定のコアが使う extra の欠落を起動時に知らせる

## やること

`skill-tools tools install agentflow` などで extra が `[claude]` だけに戻ると、codex コアは実行の途中（`run()` の import）で初めて失敗する。ワークフローの起動時（エージェントを呼ぶ前）に、そのワークフローの設定が使いうるコアの SDK が import できるかを検査し、足りなければ再インストールのコマンド（例: `uv tool install --editable "<agentflow のパス>[claude,codex]"`）を添えて止める。

## 読むべきファイル・実行推奨Grep

**コアの契約と既存の案内を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/common/interface.py` — `Core` の契約と `check_core`
- 読む: `workflow/agentflow/src/agentflow/cores/codex/core.py` — `INSTALL_HINT` と `run()` 内の遅延 import（claude / copilot / cursor も同じ形）
- 読む: `workflow/agentflow/src/agentflow/cores/AGENTS.md` — コアを足すときの約束（SDK は `run()` の中で遅延 import）
- 読む: `workflow/agentflow/src/agentflow/cores/test_core_contract.py` — 契約テスト

**起動時の検査の置き場所を確認するため（優先度: 中）**

- 読む: `workflow/agentflow/src/agentflow/common/config.py` — `ComponentConfig.cores`（コンポーネントが使いうるコア）
- 読む: `workflow/agentflow/src/agentflow/common/cli.py` — `load_config_or_exit` と各ワークフローの起動の流れ
- Grep: `INSTALL_HINT` — 既存の案内文

## 触るファイル

### 変更

- `workflow/agentflow/src/agentflow/common/interface.py` — `Core` に任意のフック（例: `missing_dependency() -> str | None`。SDK を `importlib.util.find_spec` で確かめ、無ければ extra 名を返す）を足す。CLI コア（copilot_cli・agy）や pnpm コア（cline）は既存のバイナリ検査に任せ、このフックでは何もしない
- `workflow/agentflow/src/agentflow/cores/{claude,codex,copilot,cursor}/core.py` — フックの実装（extra 名と import するモジュール名）
- `workflow/agentflow/src/agentflow/common/cli.py` — Step2 で足した `load_config_or_exit(..., workflow=)` の中で、起動するワークフローの全コンポーネントの `cores` を集め、欠けた extra をまとめて 1 回で案内して終了。`--model` で `allowed_models` の外のモデルを選んだときは、そのコアも parse 後に同じ検査をする（各 main の `parse_args` の直後）
- `workflow/agentflow/src/agentflow/cores/test_core_contract.py` と `common` のテスト — 欠落時の案内（`find_spec` を差し替えて試す）。既存の `SDK_MODULES`（コア名 → モジュール名）はフック側へ移し、二重管理しない
- `workflow/agentflow/AGENTS.md`、`workflow/agentflow/src/agentflow/cores/AGENTS.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                            | 理由                                                                                             |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 検査は import ではなく `find_spec` で行う                                                       | SDK の import は重く、起動を遅くしない。「入っているか」が分かれば十分                           |
| 検査対象は起動するワークフローのコンポーネントが使いうるコア（`allowed_models` から決まる）全部 | 実行の途中でタスクの model に切り替わって初めて落ちるのを防ぐ。使わないコアの extra は要求しない |
| 案内のコマンドは、足りない extra と入っている extra を合わせた一覧で出す                        | 入れ直しで別の extra を落とす FB と同じ事故を繰り返させない                                      |
| `registry/repo-tools.yaml` の install と skill-tools は変えない                                 | 概要の「主要な決定事項」参照                                                                     |

- 注意: `--help` だけのときは検査しない（ヘルプを読むためにインストールを求めない）。`load_config_or_exit` で `--help` を見分けられなければ、検査は `parse_args` の後に置く（Step2 の起動時検査とは置き場所が分かれてよい）。
- 注意: `find_spec` には実際の SDK のトップレベル名（`claude_agent_sdk`・`openai_codex` など、各コアが `run()` で import している名前）を使う。`copilot` のような一般的な名前は別パッケージに一致しうるので、コアの import 文と同じ名前を使う。
- 注意: 受け入れテスト（`workflows/test_contract.py` など）が本物の SDK コアで起動処理を通る場合、テスト環境に extra が無いと落ちる。テストでは検査を差し替える。
- 注意: 案内のコマンドで入れ直しても、次の `skill-tools tools install agentflow` でまた `[claude]` に戻る。案内文と AGENTS.md にこの再発を添える。
- 注意: agentflow のパスは `uv tool` の editable インストール元が分からない場合があるので、案内は「`<agentflow のパス>`」をプレースホルダにするか、パッケージの場所（`agentflow.__file__` から `pyproject.toml` を探す）から組み立てる。後者が取れないときだけプレースホルダにする。

## ルール更新ポイント

- `workflow/agentflow/src/agentflow/cores/AGENTS.md` の「コアを足すとき」: SDK コアは `missing_dependency` を実装する、を追記。
- `workflow/agentflow/AGENTS.md` のインストールの節: 起動時に extra の欠落を検査すること、入れ直しで extra が戻る注意。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「コアのフックと契約テスト」「起動時の検査と案内」の 2 コミット。

## 計画との差分

- フックは `Core` のクラス属性 `sdk_module`・`sdk_extra`（両方か両方 None を `check_core` が検査）と、それを使う具象メソッド `missing_dependency()` にした。SDK コアは属性を 2 行書くだけで、契約テストの `SDK_MODULES` もこの属性から作る。
- 検査は `load_config_or_exit` の中ではなく、`common/cli.py` の `check_core_dependencies(config, workflow, cli_model)` を各ワークフローの main が `check_args` の直後に呼ぶ（`--help` を検査しないため、`--model` のコアも同じ 1 回で見る）。足りなければ `SystemExit`（終了コード 1）。
