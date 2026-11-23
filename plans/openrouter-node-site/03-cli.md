---
type: Plan Step
status: done
---

# Step3: 1 本に統合した CLI と Python 版の撤去

## やること

- `openrouter-models` CLI を `tools/openrouter/src/cli/` に作る。毎回 OpenRouter からライブ取得し、キャッシュも設定ファイルも持たない。
- サブコマンドは 3 つに絞る。
  - `list` — 人気順の一覧（旧 `model-list` 既定）。`--provider`・`--id`（部分一致・新しい順）・`--limit`
  - `providers` — 作成組織 slug の一覧（旧 `--list-providers`）
  - `compare` — `intelligence_index` と価格の Pareto 最適モデルを表で出す（旧 `--pareto`）。`--price prompt|completion`・`--provider`（カンマ区切り）・`--min-index`・`--domains`
- 全サブコマンドに `--json`、CLI に `--version`。
- `compare --domains` は、OpenRouter が返す領域別指数（スナップショットの `domainIndexes`。`engineering_index` など）の列を足す。API キーは要らない。表示の最後に、指数が Artificial Analysis 由来である旨を 1 行出す。
- Python の `model-list`・`model-select` を削除し、uv workspace から外す。

## 読むべきファイル

### 引き継ぐ CLI の振る舞い（優先度高）

- `tools/openrouter/model-list/model_list/cli.py` / `format.py` — 引数の検証範囲（`--limit` 1〜1000 など）、表と JSON の列、未知 slug の扱い（一覧では空表で 0 終了、Pareto ではエラー）
- `tools/openrouter/model-list/README.md` — 利用者向けの約束事（ここを新 README に引き継ぐ）

### 前例

- `tools/llm/aim2/src/cli.ts` — 引数パースのやり方（依存を増やさずに `node:util` の `parseArgs` を使うか、既存の選択に合わせる）
- `maintenance/docs/tools-directory-layout.md` — `--version` とバージョンメタデータの期待

## 触るファイル

- `tools/openrouter/src/cli/index.ts`（新規）— エントリ。サブコマンドの振り分けと `--version`
- `tools/openrouter/src/cli/commands/*.ts`（新規）— `list` / `providers` / `compare`
- `tools/openrouter/src/cli/format.ts`（新規）— 表（等幅整形）と JSON
- `tools/openrouter/tests/cli.test.ts`（新規）— `fetch` を差し替えて HTTP を呼ばずに検証する。`--domains` の有無の両方を含める
- `tools/openrouter/package.json`（変更）— `bin: { "openrouter-models": "./dist/cli.js" }`
- `tools/openrouter/README.md`（書き直し）— 2 CLI の索引 → 1 CLI の README。インストールは `pnpm --filter openrouter-models build` と `pnpm link --global` 等、aim2 の README に合わせる
- `tools/openrouter/AGENTS.md` / `CLAUDE.md`（新規）— `@./README.md` の取り込み
- `tools/openrouter/model-list/`・`tools/openrouter/model-select/`（削除）— 追跡ファイルは `git rm`。gitignore 済みの `output/`（`pareto.json`・`report.html`）、`*.egg-info/`、`.DS_Store` も手元から消し、フォルダが残らないことを確かめる
- `pyproject.toml`（変更）— workspace メンバーから 2 行を削除
- `uv.lock`（再生成）— `uv lock`
- `registry/local-configs.yaml`（変更）— `tools/openrouter/model-select/config.toml` の宣言を削除

## 決定事項・注意点／落とし穴

- HTML レポート（旧 `model-select`）は CLI に移さない。bucket 分けの表示はサイトだけが持つ。README に「詳しい比較はサイトで」とサイト URL を書く（URL は Step5 で確定後に追記）。
- `compare` の既定は、指標 `intelligence_index`、下限 20（旧 `model-select` の既定）、9 系統、価格軸 `prompt`。旧 `model-list --pareto` の `coding_index` は全件 null になったので引き継がない。README の移行メモにそのことを書く。
- `--metric` は作らない（Step1）。
- 旧 `--rebuild` と `output/` は無くなる。毎回取得なので、連続実行でレート制限に触れたら旧 README の「API キー対応を検討」をそのまま既知の制約として残す。
- 削除前に、ユーザーの環境に `uv tool install --editable` で入った旧 `model-list`・`model-select` が残る。README の移行メモに `uv tool uninstall model-list model-select` を書く。
- `uv.lock` は他エージェントが同時に触ることがある。`uv lock` 後の差分が openrouter の 2 パッケージ分だけであることを確認してからコミットする。
- `local-configs.yaml` を変えると pre-commit と CI の検査対象が変わる。削除と同じコミットに含める。

## ルール更新ポイント

- `tools/openrouter/README.md`（このステップで書き直し）: サブコマンドの一覧、`core` 共有の規約（Step2 参照）、旧コマンドからの対応表

## 進め方

- **実行主体**: メインのエージェントが直接進める。
- **TODO化**: 「CLI 実装＋テスト」「README・AGENTS.md」「Python 版削除＋workspace・local-configs 更新」の 3 TODO。最後の TODO は新 CLI を手元で実際に叩いて旧版と出力を見比べてから行う。

## 実行中に判明した変更

- Step1 の結果を反映した: `--metric` をやめて intelligence だけにし、`compare` の既定の下限を 20 にした。AA キーがあるときだけ動く `--breakdown` を足した。
- Step2 の結果を反映した（2026-11-23）: AA API による `--breakdown` をやめ、OpenRouter の領域別指数を出す `--domains` にした。`ARTIFICIAL_ANALYSIS_API_KEY` は使わない。下限の既定は `core` の `DEFAULT_MIN_INTELLIGENCE`（20）。詳細 → [progress/02-core-results.md](progress/02-core-results.md)
- Step3 の実装で決めた細部（2026-11-23）:
  - `--domains` は値を省けば全領域、カンマ区切りで領域を選べる（`engineering`・`engineering_index`・見出し名 `finance` のどれでも可）。領域は 11 本あり全部を出すと表が広いため。JSON では `domains` に API のキー名のまま入れる。
  - Artificial Analysis 由来の 1 行は `--domains` の有無にかかわらず `compare` の表の最後に出す（`intelligence_index` も AA 由来のため）。JSON には出さない。
  - `--min-index` の下限は 0（旧 model-list の 20 はキャッシュの都合だったので引き継がない）。
  - `compare` は API 側でも `model_authors`・`min_intelligence_index` で絞り（転送量削減）、手元のスコープ判定を安全網にする。`list`（`--id` なし）は `maxPages: 1` で先頭 `--limit` 件だけを取る。
  - 終了コードは 0（成功）・1（取得失敗）・2（引数の誤り）。
  - 旧 `model-list` と `list`・`providers` の JSON 出力が一致することを実データで確認した（表は行末の空白を落とした差だけ）。
  - `tools/README.md` と `tools/llm/aim/README.md` の旧ツールへのリンクは、切れるのでこのステップで直した。`maintenance/docs/tools-directory-layout.md` の記述は Step6 のまま。
  - uv.lock からは 2 パッケージに加えて、model-select だけが使っていた `jinja2`・`markupsafe` も消えた。
