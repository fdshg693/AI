---
type: Plan Step
status: implementing-done
---

# Step 3: フックの配布ファイルから元のソースへの対応表を出す（agent-tooling 側）

## やること

配布するフックのファイル（`generated/<agent>/<id>.py`）は、`build/build.py` が `scenarios/`・`core/`（common）・`adapters/` の複数のファイルを 1 つにまとめたビルド成果物で、配置先で直したものをそのまま書き戻しても次の `generate` で消える。Step 4 が元のソースへ書き戻せるように、ビルド時に「配布ファイルのどの行範囲が、どのソースファイルから来たか」の対応表と、再ビルドのコマンドを書き出す。

- `build.py` が `generated/sourcemap.json` を書く。中身: `schemaVersion`、`build`（source ルート相対で実行する再ビルドのコマンド。例 `just --justfile agent-compat/hooks/agent-tooling/justfile generate`）、`check`（同じく `generate-check`）、配布ファイルごとの区間の一覧（配布ファイルでの開始行・終了行、元のファイルの source ルート相対パス、区間の種類 `inlined`／`adapter`／`header` など）。
- seed ファイルと、そのままコピーするだけのファイル（kilo の `.ts` など `copies`）は「区間 1 つ・元ファイル 1 つ」として載せる。

## 読むべきファイル・実行推奨Grep

**ビルドの仕組みを確認するため（優先度: 高）**

- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/build/build.py` — インライン化の手順（`# --- inlined from <path> ---`・`# --- adapters/<agent>/<file> ---` の区切りの出し方、import の書き換え、`copies`、seed のコピー、`--check`）
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/claude/agent_mailbox.py` — 実際の区切りの形
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`・`agent-compat/hooks/agent-tooling/agent_tooling/hooks/justfile` — `generate`／`generate-check` の運用

**互換性を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/hooks/catalog.py` — `catalog.json` と `repo-hooks.yaml` は未知のキーで止まる厳格な検証。ここに新しいキーを足すと古い skill-tools がフックを一切扱えなくなる
- 読む: `maintenance/docs/hook-distribution.md` — 配布の流れと、generated/ をコミットする前提

## 触るファイル

- 変更: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/build/build.py` — 区間の記録と `generated/sourcemap.json` の書き出し、`--check` での比較対象への追加
- 新規（生成物）: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/sourcemap.json`
- 変更: `agent-compat/hooks/agent-tooling/tests/` の build のテスト — 区間が配布ファイルの全行を重なりなく覆うこと、各区間の中身が元ファイルの行の並びと（import の書き換え以外）一致すること
- 変更: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/README.md`（または hooks の AGENTS.md） — `sourcemap.json` の意味と、skill-tools が読むこと

## 決定事項

| 決定                                                                                                                             | 理由                                                                                                                 |
| -------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| 対応表は `catalog.json` にも `repo-hooks.yaml` にも入れず、`catalog.json` と同じディレクトリの別ファイル `sourcemap.json` にする | 両者は skill-tools が未知のキーで止まる厳格な検証をしている。別ファイルなら古い skill-tools は読まないだけで壊れない |
| 区切りのコメント（`# --- inlined from ... ---`）を解析させず、ビルドが行範囲を数えて書く                                         | コメントの書式は人向けで、変わっても気づけない。ビルドが自分で出した行数なら必ず合う                                 |
| 区間ごとに「元ファイルの何行目から何行目か」も記録する（import を書き換えた行は除外の印を付ける）                                | Step 4 が差分を元ファイルの行へ戻すとき、文脈一致だけに頼らずに済む                                                  |

## 注意点・落とし穴

- `generate-check` が CI・pre-commit で走っている。`sourcemap.json` も `--check` の比較対象に含めないと、ビルドと食い違った対応表がコミットされうる。
- agent-compat はサブモジュール。コミットはその中で行い、アンブレラでポインタを更新する。
- このステップは skill-tools の挙動を変えない（Step 4 より先に入れても害が無い）。

## ルール更新ポイント

- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`（既存に 1 項目）: generated/ に `sourcemap.json` があり、skill-tools の `hooks upstream` が読む契約であること（形を変えるなら `schemaVersion` を上げる）

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「区間の記録とテスト」「sourcemap.json の書き出しと `--check`」の 2 項目、agent-compat の中の 1 コミットにまとめてよい。

## 実行中に判明した変更

- 区間の種類は `inlined`・`adapter`・`docstring`・`metadata`（PEP 723）・`copy`・`seed` が元の行を持ち、`imports`（まとめた import。これが「import を書き換えた行」の印）・`build`（shebang・区切り・Copilot の判定・整形で増えた空行）・`formatted`（整形で書き換わった行）は持たない。ビルドが落とした元の行（import・インライン先の docstring・`__main__` 節）は区間の間の飛びとして表れる
- Ruff の整形で空行の数が変わる（空行以外の差分は 0 件）。整形前に数えた行の出どころを、整形後の行へ difflib で写す（`map_formatted`）
- source ルート相対のパスとコマンドは、`build.py` の定数（`SOURCE_ROOT_PREFIX`・`BUILD_COMMAND`・`CHECK_COMMAND`）で持つ。UTF-8 でない seed・copy は載せない（今は無い）。詳細は [03 の実装メモ](progress/03-implementation-notes.md)
