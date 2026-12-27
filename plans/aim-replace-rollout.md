---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  prepare: done # tools のプランの prepare と、agent-compat のプラン
  swap: done # tools のプランの swap と、アンブレラの登録・workspace を続けて行う
  callers: done # skills のプランと、workflow の 1 か所
  docs: done # アンブレラの文書
  install: done # この Mac に入れて動かす
  wrap-up: paused
---

# aim を廃止し、aim2 を aim にする 実装プラン（親プラン）

## やること

Python 製の `tools/llm/aim` を完全に廃止し、Node 製の `tools/llm/aim2` を `tools/llm/aim`・コマンド名 `aim` にする。終わったとき、`aim2` という名前のフォルダ・コマンド・スキル・登録は残らない。互換用の別名も作らない。

対象はこの Mac だけ。ほかの端末の入れ直しや、旧版の利用者への案内は扱わない（2026-12-28 ユーザー決定）。

| 順  | リポジトリ   | 作業                                                                                          | 次へ進む条件                                                                                          |
| --- | ------------ | --------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| 1   | tools        | `plans/aim-replace.md` の `prepare`                                                           | `aim2` のテストと型検査が通る                                                                         |
| 1   | agent-compat | `recommend_skills` フックを `aim` コマンドの起動に変える（済み。`df8e07d`。プランは削除した） | `aim_cli` の import が agent-compat から消えた                                                        |
| 2   | tools        | 同 `swap`                                                                                     | 下の umbrella の行と続けて行う。間を空けない                                                          |
| 2   | umbrella     | このプランの `swap`                                                                           | `uv lock --check`・`pnpm install --frozen-lockfile`・`uv run --frozen` が通り、`.venv/bin/aim` が無い |
| 3   | skills       | `plans/aim-callers.md`                                                                        | 旧 aim のエラー文言と `uv tool install --editable tools/llm/aim` が skills から消えた                 |
| 3   | workflow     | `auto_refactor/scope.toml` だけ（小さいので、ここで扱う）                                     | 下の「触るファイル」のとおり                                                                          |
| 4   | umbrella     | このプランの `docs`                                                                           | 下の Grep で、残す場所だけになった                                                                    |
| 5   | —            | このプランの `install`（コミットするものは無い。結果は完了記録に書く）                        | 下の確認がすべて通る                                                                                  |

**install で確かめること**

1. `aim --version` が新しい版を返し、`command -v aim2` が何も返さない。`uv run which aim` が `.venv` の中を指さない。
2. `aim --list-models` と `aim --cost` が動く（API キー不要）。
3. 単発・標準入力・`--parallel --format json`・`--session-id` での継続を 1 回ずつ（OpenRouter の料金が少しかかる）。
4. skills のスクリプトを 1 本、`--model` に無い略記を渡して動かし、`aim --list-models` へ案内される。
5. `skill-tools tools list` に `aim` が 1 件だけ出て、`skill-tools doctor` が aim について新しい問題を出さない。

## 読むべきファイル・実行推奨Grep

**入れ替えで壊れる所を確かめるため（優先度: 高）**

- 読む: `maintenance/docs/repo-tools-config.md`、`maintenance/docs/uv-workspace.md` — 登録と workspace の決まり
- 読む: `maintenance/docs/tools-directory-layout.md` の「役割索引」 — 置き場所を変えたときに一緒に直すもの
- 実行: `just --justfile maintenance/scripts/justfile skill-tool-impact aim`（`aim2` も）

**残りの参照を探すため（優先度: 高）**

- Grep: `\baim2\b`、`aim_cli|aim-cli-v|editable tools/llm/aim`（`--hidden`。`node_modules/`・`.venv/`・`temp/`・`output/` を除く。サブモジュールも）

## 触るファイル

### swap（アンブレラ）

- `pyproject.toml` — workspace の `members` から `tools/llm/aim` を外す
- `pnpm-workspace.yaml` — `tools/llm/aim2` を `tools/llm/aim` に
- `uv.lock`・`pnpm-lock.yaml` — 更新する。`uv lock --upgrade` は使わない
- `registry/repo-tools.yaml` — `aim` を今の `aim2` の内容（パスは `tools/llm/aim`）にし、`aim2` を消す。`release: true` は付けない。`description` の説明のコメントにある例も直す
- `registry/device-setup.yaml` — `hook-aim-key` の `when` に `recommend_skills` を足す（`covers.hooks` には足さない。`distributable: false` のフックは検査が知らず、エラーになる）。`openrouter-key` から `aim2` を外す。`checkout-models-aim` と `checkout-models-aim2` を 1 つにする
- `registry/local-configs.yaml` — `aim2` の項目を消す
- `registry/versions.yaml` — `monthly_hold` の `used_by` と `reason`
- `registry/meta_field.yaml` — `requires_install` の例（旧 aim の入れ方）
- `docs/integrations/justfile` — `aim-local` を pnpm での導入に変え、`aim-git` を消す
- `maintenance/scripts/skill/set/skill_meta_field_fill.py` — `AIM_INSTALL_HINT`
- `maintenance/scripts/analysis/whitelist/signatures.py` — `aim_cli.py` のための `option_string`。ほかに使う所が無ければ消す
- `maintenance/scripts/skill/util/skill_tool_graph.py` — docstring の例

### callers（workflow）

- `agentflow-workflows/src/agentflow_workflows/auto_refactor/scope.toml` — Python の `tools/llm/aim` のグループと、その上のコメントを消し、`ts:tools/llm/aim2` を `ts:tools/llm/aim` に
- 同じフォルダの `README.md` — `--package tools/llm/aim` の例を、残る Python パッケージに

### docs（アンブレラ）

- `README.md`・`README_EN.md` — `models.json` の案内を 1 つに。`pyproject.toml` の説明の例を、残る Python ツールに
- `docs/integrations/cli-tools.md` — 1 章の導入手順、リリース対象の表と件数、ピン留めの例、`aim-cli` を使った誤解決の例
- `maintenance/docs/` — `aim-automation.md`・`tool-companion-skills.md`・`tool-conventions.md`・`tools-directory-layout.md`・`uv-workspace.md`・`skill-tool-relations.md`・`repo-tools-config.md`・`skill-tools-contract.md`・`model-selection.md`
- `maintenance/plugin/skills/` — `discovering-skills/patterns/` の `repo-tool-building.md` と `batch-ai-processing.md`（消える `docs/library.md` を案内している）、`upstream-docs-sync/README.md`
- `plans/dependency-policy/` の `08-found-issues.md`（これから行う `zod` の更新の対象）と `00-overview.md`（対象外の項目） — `aim2` を `aim` に
- `.devcontainer/Dockerfile` — uv の説明のコメント
- `docs/integrations/index.md` — `cli-tools` の説明を、`cli-tools.md` の `description` に揃える
- tools の `_plugin/my-tools/skills/` にある `tav-cli/digest.md`・`ms-learn/digest.md` — `aim --parallel` は「永続化しない」という説明

`docs/integrations/device-setup.md`・ルートの `repo-tools.yaml`・`.claude-plugin/skill-catalog.json` は生成物なので、手で直さない。

### この Mac（git の管理外）

- `tools/llm/aim/models.json` — `models.json.example` から作る
- `OPENROUTER_API_KEY` — 環境変数か `tools/llm/aim/.env`。ユーザーが設定する

## 決定事項・注意点／落とし穴

| 決定                                                 | 理由                                                                                                                                                                                                                                 |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 旧 aim の `--web` は移さない                         | 2026-12-28 ユーザー決定。リポジトリの中に使っている所が無い                                                                                                                                                                          |
| `recommend_skills` フックは、CLI を呼ぶ形で残す      | 2026-12-28 ユーザー決定。Python のライブラリとしての `aim` は無くなる                                                                                                                                                                |
| `release: true` を外す                               | タグと Release はほかの端末へ配るためのもので、対象外。`aim2` も配っていなかった。過去の `aim-cli-v*` のタグと Release は残す。公開サイト `site/tools-site` からは `aim` のページが消える                                            |
| スキル名は `aim-cli` のまま、中身を `aim2-cli` に    | `requires_skills: aim-cli` を書いたスキルを直さずに済む                                                                                                                                                                              |
| 日付付きの記録・テストの架空の `aim2` は書き換えない | `plans/dependency-policy/progress/` と完了済みのステップ（`01`・`03`・`05`）・workflow の `dogfood/findings/`・`docs/log.md`・`CHANGELOG.md` は当時の記録。`test_bump_tool_versions.py` などの `tools/aim2` は架空のリポジトリの名前 |

**この Mac の今の状態（2026-12-28 に確認）**

- `aim` も `aim2` も入っていない。どちらにも `.env`・`models.json` が無い。`tools/llm/aim2/logs/` にあるのは、テストが書いた記録だけ。移すデータも、外すものも無い。
- aim を呼ぶフック（`summarize_read`・`summarize_webfetch`・`translate_prompt`・`recommend_skills`）は入っていない。
- エージェントのシェルでは、pnpm のグローバルの bin（`~/Library/pnpm/bin`）が PATH に無く、`OPENROUTER_API_KEY` も無い。`install` の前に、ユーザーのターミナルでも同じかを確かめ、無ければ `pnpm setup` とキーの設定をユーザーに頼む。

**落とし穴**

- `tools/llm/aim` から `pyproject.toml` が消えた瞬間から、アンブレラの `pyproject.toml` を直すまで、すべての `uv run` が失敗する（pre-commit も、ほかのエージェントの作業も）。次の順に進める。
  1. tools の移動と、上の「swap（アンブレラ）」のファイルを、両方とも作業ツリーで直す。tools のコミットの検査は、アンブレラの `uv.lock`・`registry/repo-tools.yaml`・`registry/local-configs.yaml`・`registry/device-setup.yaml` も読む。
  2. `uv lock` の後に `uv sync --all-packages` を実行する。`uv run` の同期では、旧 `.venv/bin/aim` が消えない。残ると、`uv run` から起動する `skill-meta-fields-fill` などが、壊れた旧 `aim` を先に見つける。
  3. tools、アンブレラの順に続けてコミットする。
- **`swap` を始める条件**: ほかの人の未コミットの変更が片付いていること。サブモジュールに 1 つでも残っていると、アンブレラのコミットが検査で止まり、tools だけがコミット済みになる。2026-12-28 の時点では `registry/device-setup.yaml`・`registry/local-configs.yaml`・`README_EN.md`・`maintenance/docs/tool-companion-skills.md`・`uv.lock` と `workflow/` にある。残っていたら、混ぜずにユーザーに相談する。
- `main` へ出すときは、アンブレラの `registry/repo-tools.yaml` を tools より先に入れる。`tool-release.yml` はアンブレラの `main` を読むので、逆にすると、`release: true` が残ったまま Node 版の `aim` の Release が作られる。push とマージはユーザーが行う。
- `callers` が終わるまで、skills のスクリプトの一部は、`--model` の間違いを案内できず、一般的な失敗の文になる。処理の結果は変わらない。`openrouter-docs` の `aim_cli.py` へのリンクも切れているので、`callers` が終わるまで push しない。

## ルール更新ポイント

- `maintenance/docs/tool-conventions.md`: 固定パスの `.env` の参照実装を、`aim_cli.py` から新しい aim の `src/config.ts` に替える。
- `maintenance/docs/tools-directory-layout.md`: 単一モジュールの例（`aim_cli.py`）と、`[project.scripts]` の例（`aim = "aim_cli:main"`）を、残る Python ツールに替える。
- `maintenance/docs/tool-companion-skills.md`: ログの例は「応答本文を含まない」と書いているが、新しい aim は応答本文も保存する。例を直す。
- `maintenance/docs/aim-automation.md`: `aim` の説明に、直接つなげるプロバイダと会話の継続を足す。
- `maintenance/docs/repo-tools-config.md`: `description` と `stage_fixed` の説明にある `tools/llm/aim/pyproject.toml` の例を替える。
- 新しい規則は足さない。

## 進め方

- **実行主体**: メインエージェント。`swap` は途中で止めない。`docs` の書き換えと `callers` は、範囲を渡してサブエージェントに任せてよい。

## 報告事項

- [x] 新しい aim はログに応答本文を残し、`cost` は常に空。旧 aim は逆だった（プラン作成時） → 報告のみ
- [x] 旧 aim は呼び出しごとの `trace_id` を OpenRouter にも送っていた。新しい aim は送らないので、Grafana Cloud のトレースと突き合わせられなくなる（プラン作成時） → 報告のみ
- [x] 新しい aim のテストは CI で動かない。旧 aim の pytest は動いていた（プラン作成時） → 別のプランへ: `plans/aim-ci-and-install.md`
- [x] aim2 のテストは、本物の `logs/` に記録を書く（プラン作成時） → 別のプランへ: tools の `plans/aim-followups.md`
- [x] Windows では、pnpm で入れた `aim` は `aim.cmd` になり、agent-compat の `common/aim_client.py` にある `run_aim` の `subprocess.run(["aim"])` では起動できない見込み。`recommend_skills`・`summarize_read`・`summarize_webfetch`・`translate_prompt` の 4 本に当たる。未確認で、直していない。この Mac は影響なし（prepare） → 別のプランへ: agent-compat の `plans/aim-client-fixes.md`
- [x] 新しい aim はプロンプトと応答をログに残すので、`recommend_skills` を入れると、送信したプロンプト（先頭 4,000 字）が、まとまり（スキル 30 件ずつ）の数だけ aim のログに溜まる（prepare） → 別のプランへ: agent-compat の `plans/aim-client-fixes.md`
- [x] `summarize_read`・`summarize_webfetch`・`translate_prompt` は `--no-expand` を付けずに `aim` を呼ぶので、渡した本文の中の `@path` を展開しうる。直すなら、`run_aim` に `expand_paths=False` を渡す（prepare） → 別のプランへ: agent-compat の `plans/aim-client-fixes.md`
- [x] `recommend_skills` は `uv run` で動くので、PATH より先に `.venv/bin/aim` を見つける。旧 `aim` がそこに残っている間は、新しい `aim` を入れても旧版が `--no-expand` でエラーになり、何も提示されない。`swap` の `uv sync --all-packages` で消えたことを確かめる（prepare） → このプランで対応: `.venv/bin/aim` が無いことを `install` で確かめた
- [x] `registry/repo-tools.yaml` の `aim` の `install`（`cd tools/llm/aim && pnpm add -g .`）はビルドをしない。`dist/` は git に無いので、新しい clone で `skill-tools tools install aim` を使うと、動かない `aim` が入る見込み（未実行。aim2 のときから同じ）。`install` では `just --justfile docs/integrations/justfile aim-local`（ビルドもする）を使う。直すなら、`aim-cli` スキルの `requires_install` と `registry/meta_field.yaml` の例も揃える（swap） → 別のプランへ: `plans/aim-ci-and-install.md`
- [x] `pnpm-workspace.yaml` のパスを変えて普通に `pnpm install` すると、関係の無い `ai` と `zod` の版まで上がった。`pnpm-lock.yaml` のキーだけを書き換えて避けた（swap） → 報告のみ（注意点は `plans/aim-ci-and-install.md` にも書いた）
- [x] `uv sync --all-packages` は、extra で入れた `cursor-sdk`・`github-copilot-sdk`・`openai-codex` を `.venv` から外す（swap） → 報告のみ
- [x] `ai-sdk-docs` と `apify-docs` の `SKILL.md` は、6000 文字を超えると常に要約するように読める所がある。実際は `--summarize` を付けたときだけ。以前からのずれで、直していない（callers） → 報告のみ
- [x] `maintenance/docs/tool-conventions.md` は、パッケージ化したツールの `.env` の例に `tav_core/environment.py` を挙げているが、tav は `.env` を読まない。`tav_core/__init__.py` の docstring も同じ。以前からのずれで、直していない（docs） → 別のプランへ: 文書は `plans/aim-ci-and-install.md`、docstring は tools の `plans/aim-followups.md`
- [x] `tools/` に、単一モジュールの Python ツールはもう無い。`tools-directory-layout.md` の「単一モジュール」は、例を付けずに規則だけを残した（docs） → 報告のみ
- [x] agent-compat の `common/aim_client.py` に、旧 aim 向けの説明（OpenRouter 専用）と、Node 版には効かない `PYTHONIOENCODING` が残っている。動作には影響なし（docs） → 別のプランへ: agent-compat の `plans/aim-client-fixes.md`
- [x] `skill-tools doctor` は `tools/llm/aim/.env` を見ない。キーをそこにだけ置くと、`aim` は動くのに `openrouter-key` が `missing` のまま出る。`aim` 以外（`pwdo`・`pwq`・`skill-tools index`）でキーを使うなら、環境変数にも要る（install） → 別のプランへ: `plans/aim-ci-and-install.md`

## 完了記録

- **install**（2026-12-28）: `models.json` を見本から作り、`aim-local` で `aim` 0.2.0 を入れた。PATH とキー（`tools/llm/aim/.env`）はユーザーが設定した。「install で確かめること」の 1〜5 がすべて通った。4 は `ccusage-docs/extract_doc_section.py` で、未知の略記の案内と、要約の成功の両方を確かめた。
- **完了範囲**: Python 製の `aim` を廃止し、Node 製の `aim2` を `aim` にした。`aim2` という名前のフォルダ・コマンド・スキル・登録は残っていない（決めたとおり、当時の記録と架空の例は除く）。
- **計画との差分**: 差分なし。
- **残る作業**: 報告事項の行き先の 3 本のプラン。push と `main` へのマージはユーザーが行う（アンブレラを tools より先に `main` へ入れる）。
