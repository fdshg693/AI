---
type: Plan Step
status: implementing-done
---

# Step 4: 配置先で直したフックを元のソースへ書き戻す `hooks upstream`

## やること

`skill-tools hooks upstream [<hook-id>...] [--agent a,b] [--project-dir DIR | --global] [--dry-run] [--force] [--patch [FILE]]` を足す。

1. manifest の hooks の記録（配置したファイルごとの SHA-256 = B）と配置先のファイル（L）を比べ、変わったファイルを見つける。
2. source の配布ファイル（S = `generated/<agent>/<file>`）が B と同じなら、S と L の差分を取り、Step 3 の `sourcemap.json` で各ハンクを元のソースファイルの行へ対応させ、元ファイルに当てる。
3. `sourcemap.json` の `build` を source ルートで実行して配布ファイルを作り直し、作り直した配布ファイルが L と一致するかを確かめる。一致しなければ元ファイルへの変更をすべて戻して止める（`--patch` を案内）。
4. 一致したら manifest のそのファイルのハッシュを L に付け直す。同じフックの他のエージェント向けの配布ファイルも作り直されて変わるので、「他のエージェント・他のプロジェクトは `hooks update` で取り込む」と案内する。

- 登録エントリ（`.claude/settings.json` などの手編集）は書き戻さない。`skip: registration edited` と出し、変えたい値（matcher・timeout 等）は source の `scenarios/<id>/hook.yaml` を直すよう案内する（manifest はエントリのハッシュしか持たず、どの値をどう変えたかを特定できない）。
- seed ファイルは利用者が編集する前提でハッシュを追跡していないので対象外。
- `--patch` は、元ファイルのパスに読み替えた unified diff を出す（対応できなかったハンクは配布ファイルのパスのまま残して印を付ける）。

## 読むべきファイル・実行推奨Grep

**フックの記録と drift を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/hooks/install.py` — manifest の hooks 記録（`files` のハッシュ、登録エントリの `sha256`）、drift の判定、ロックと transaction
- 読む: `tools/skill-tools/skill_tools/hooks/catalog.py` — カタログの読み方（`sourcemap.json` を同じディレクトリから読む実装の置き場所）
- 読む: `tools/skill-tools/docs/hooks.md` — `hooks update` の drift 判定と `--force`

**Step 1・2 の実装を再利用するため（優先度: 高）**

- 読む: Step 1・2 で作った `tools/skill-tools/skill_tools/install/upstream.py` — source の一致確認、書き込み先の検査、退避と復元、git リポジトリの案内、`--patch` の生成。フックでも同じものを使う

**ビルドの実行を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/cli/tools_cmd.py` — source ルートでコマンドを実行する既存の実装（`tools install`）。シェル・作業ディレクトリ・失敗時の終了コードを合わせる
- 読む: Step 3 で決めた `sourcemap.json` の形

## 触るファイル

- 新規: `tools/skill-tools/skill_tools/hooks/upstream.py` — 変わったファイルの検出、ハンクの元ファイルへの対応と適用、再ビルドと一致確認、manifest の付け直し
- 新規: `tools/skill-tools/skill_tools/hooks/sourcemap.py` — `sourcemap.json` の読み込みと検証（無い・`schemaVersion` が違うときは「このカタログは書き戻しに対応していない」として `--patch` のみ可）
- 変更: `tools/skill-tools/skill_tools/cli/hooks.py` — `upstream` の登録と `--help`
- 変更: `tools/skill-tools/pyproject.toml`・`tools/skill-tools/CHANGELOG.md` — 版と見出し
- 新規: `tools/skill-tools/tests/test_hooks_upstream.py` — 一時 source にミニのビルドスクリプトと sourcemap を置いて、書き戻し→再ビルド一致、不一致での巻き戻し、source の配布ファイルが B と違うときの衝突、登録エントリの skip、`--patch` のパスの読み替え

## 決定事項

| 決定                                                                                                                                                                                | 理由                                                                                                                                           |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 書き戻しの成否は「再ビルドした配布ファイル = L」で判定する                                                                                                                          | ハンクの対応がずれても、ビルドの結果が配置先と同じなら元ファイルへの変更は正しい。違えば機械的な書き戻しを諦めて人／エージェントに渡す方が安全 |
| 差分の当て方は「区間内の元ファイルの行番号で当て、文脈が合わなければ ±数行で文脈一致を探す」。元の行を持たない区間（`imports`・`build`・`formatted`）にかかるハンクは対応不可とする | インライン化で import 行は書き換わっており、そこへの変更は元ファイルでは別の形になる                                                           |
| ビルドのコマンドは `sourcemap.json` の `build` だけを実行する（skill-tools がコマンドを組み立てない）                                                                               | ビルド方法は agent-tooling 側の都合で、skill-tools はそれを知らない汎用 CLI のままにする                                                       |
| 再ビルドで他のファイル（他エージェント向けの配布ファイル、`catalog.json`）が変わるのは正常として許す。ただし `generate-check` 相当（`check`）が通ることは確かめる                   | 1 つの scenario を直すと全エージェントの配布ファイルが変わるのがビルドの性質                                                                   |
| 終了コード: 書き戻せない（対応表が無い・対応不可のハンク・再ビルド不一致）は 4、source の不一致・GitHub source は 3                                                                 | Step 1 と同じ割り当て                                                                                                                          |

## 注意点・落とし穴

- ビルドは source の作業ツリー全体を書き換える。実行前に `generated/` に未コミットの変更（他のエージェントの作業）があれば止める。戻すときに他人の変更まで消さないため。
- ビルドが失敗したとき・不一致で戻すときは、元ファイルの退避からの復元に加え、もう一度 `build` を実行して `generated/` を元に戻す。
- Windows では source 側のビルドに `just` と `uv` が要る。見つからなければ終了コード 4 で、`--patch` を案内する。
- `distributable: false` のフックは自己インストール（配置先 = source）でしか入らないので、そもそも書き戻す必要が無い。対象外として skip する。

## ルール更新ポイント

- このステップでは無し（Step 6）。

## 進め方

- **実行主体**: メインエージェント。Step 3 が完了してから着手する。
- **TODO化**: 「sourcemap の読み込みと差分の対応」「再ビルドと一致確認・巻き戻し」「CLI・`--patch`・版と CHANGELOG」の 3 項目。挙動が外から見える最後の項目で版を上げる。

## 実行中に判明した変更

- Step 3 の結果: `sourcemap.json` の `files[].path` は `catalog.json` の `files[].path` と同じ（`generated/` 相対）、`source` は source ルート相対。元の行を持つ区間は `sourceStart`..`sourceEnd` が配布ファイルの `start`..`end` と 1 行ずつ対応する。形式は `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/README.md`
- コマンドの組み立ては `cli/hooks_upstream.py`（新規）に置き、`cli/hooks.py` は登録と `--help` だけにした（`skills upstream` と同じ分け方）。`--patch` の出力は `cli/skills_upstream.py` の `emit_patch` を共有する。
- 差分器は隣り合う変更行を 1 つのハンクにまとめるので、出入りの行数が同じ置き換えは区間の境目で分けてから対応させる。それ以外で区間をまたぐハンクは対応不可。詳細は [progress/04-implementation-notes.md](progress/04-implementation-notes.md)
