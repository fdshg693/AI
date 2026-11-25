---
type: Rough Plan
status: drafting
---

# pre-commit の境界まわりの残課題 ラフプラン

pre-commit のステージ境界を安全にする作業（コミット元だけを書き換える preflight / fix の分離）の検証中に見つけた、範囲外の不具合・足りない点のメモ。直すかどうかは未定。

## 見つけた不具合

- **アンブレラの `uv.lock` が作業ツリーで変わる**: `tools` のツールの版上げのあと、後段ジョブの `uv run` がワークスペースを再ロックし、アンブレラの `uv.lock` が未ステージで残る。変更前からある挙動。CI の `uv lock --check` があるので、今はポインタ更新のコミットで `uv.lock` も入れる運用で回避している（repo-layout・committing・lefthook-automation に記載済み）。
  - 案: サブモジュール側の版上げで再ロックが走らないようにする（`uv run --frozen` / `--no-sync`）／ポインタ更新のコミットのフックで `uv lock` してステージする。どちらが筋か未検討。
- **`local-configs-check` が deinit したサブモジュールで誤検知する**: deinit したサブモジュールのローカル設定を「gitignore されていない」と判定して止める。変更前からある。未 checkout のサブモジュールは検査を飛ばすか、gitlink のコミットから読むか。
- **lefthook の `Failed to save unstaged changes` が原因を示さない**: ステージした gitlink のサブモジュールが dirty だと、preflight より前に lefthook 自体が止まる。対処は lefthook-automation の「止まったときの対処」に載せたが、メッセージだけでは気づけない。lefthook の前段で検出できるか（`pre-commit` の最初のジョブより前に走る手段があるか）は未調査。

## 足りない点

- **Windows で未検証**: 次を確かめていない。
  - `just` の `invocation_directory_native()` が返す `C:\...` を `repo_git.resolve_origin()` が受け付けるか
  - PowerShell 経由の `--origin "..."` のクオート
  - パス指定コミットの `GIT_INDEX_FILE`（`next-index-*.lock`）の判定でパス区切りが効くか
  - ロック中のファイル書き換え
  - 確かめ方: Windows のチェックアウトで `uv run python plans/precommit-followups/rough/real-hooks.py <リポジトリ外の絶対パス> --setup`。本物の lefthook 設定と `just` で 23 ケースを流すハーネス（`git` の `file` プロトコルでクローンし、Junction は扱わない）。macOS では全ケース通過済み。
- **サブモジュールのコミットで `CATALOG.md` が未ステージのまま止まる**: `skills` で SKILL.md をコミットすると `CATALOG.md` が作業ツリーで再生成され、skills plugin index の検査で止まる。ステージして再コミットすれば通る。変更前のコードでも同じ。fix 段で生成したものを自動ステージ（`stage_fixed`）に乗せられないか。
- **集約生成の鮮度検査で止まる頻度**: アンブレラのコミットは、サブモジュールの HEAD が gitlink と違う・未コミットがあると止める。生成器を gitlink のコミット（git オブジェクト）から読む形にすれば止めずに済むが、全生成器の入力層を作り直す規模なので見送った。止まるのが煩わしくなったら再検討。
- **既存のテスト失敗**: `maintenance/scripts/tests/test_registered_cli_versions.py` の `aim`・`icw` が失敗する（境界の変更前の HEAD でも同じ）。境界とは無関係だが未対応。

## 次にやること

1. Windows でハーネスを流し、落ちたケースから直すかを決める。
2. `uv.lock` の扱いを決める（一番頻繁に踏む）。
3. 残りは踏んだら詳細プランにする。
