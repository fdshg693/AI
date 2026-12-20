---
type: Plan Step
status: implementing-done
---

# Step 1: Windows での本物のフックの検証と、既存テスト失敗の再現

> [00-overview.md](00-overview.md) の続き。このステップではコードを直さない。落ちたケースの直し方は、結果をもとに後続ステップのプラン本文へ書き足す。

## やること

Windows のチェックアウトで `plans/precommit-followups/rough/real-hooks.py` の 23 ケースを流し、どこで落ちるかを確かめる。あわせて、`maintenance/scripts/tests/test_registered_cli_versions.py` の `aim`・`icw` の失敗がどの環境で起きるのかを確かめる。

## 調査観点

**Windows（優先度: 高）**

- `just` の `invocation_directory_native()` が返す `C:\...` を `repo_git.resolve_origin()` が受け付けるか（`git rev-parse --show-toplevel` は `C:/...` を返す。`Path.resolve()` 同士の比較で一致するか）
- PowerShell 経由の `--origin "C:\..."` のクオート（空白・末尾の `\` を含むパスで `"` が食われないか）
- パス指定コミットの `GIT_INDEX_FILE`（`next-index-*.lock`）の判定。`repo_git.temporary_hook_index()` は `Path(...).name` を見るので、Windows の git が `/` 区切りで渡しても名前が取れるか
- `repo_git._env_for()` の「hook の index が `repo` の git dir のものか」の比較（`index_path.resolve().parent == git_dir`）が、`/` と `\` の混在で外れないか
- ロック中のファイル書き換え（版上げ・`CATALOG.md`・marketplace を書くときに、エディタやウイルス対策が開いているファイルで `PermissionError` が出ないか）
- 並列の fix ジョブが同じ index に `git add` したときの `index.lock` の競合（Windows は遅いので顕在化しやすい）

**既存テスト失敗（優先度: 中）**

- `uv run pytest maintenance/scripts/tests/test_registered_cli_versions.py` は WSL（Ubuntu 24.04）で 23 件すべて通る（2026-12-16 時点）。macOS（失敗を見た環境）と Windows で `aim`・`icw` が落ちるか、落ちるならどのアサーションか

## 調査の手順

- Windows で: アンブレラを clone し `just sub-init` のあと、リポジトリ外の絶対パスを作業場所にして `uv run python plans/precommit-followups/rough/real-hooks.py <作業場所> --setup`。2 回目以降は `--setup` なしで、ケース名を並べると個別に流せる
- 落ちたケースは、出力の末尾と `git status` を progress に貼る。原因が上の観点のどれかに当たるかを確かめる
- macOS で: `uv run pytest maintenance/scripts/tests/test_registered_cli_versions.py -k "aim or icw" -vv`

## 調査結果

- Windows で落ちたケース: なし（2026-12-20、23 ケースすべて通過）。既知の `uv.lock` の書き換え（02）と `local-configs-check` の誤検知（04）は Windows でも再現した
- 直す箇所と、反映したステップ: フック側は無し（07 は作らない）。ハーネス側の Windows 対応（UTF-8 の明示・短い作業場所・`--setup` の作り直し）を 06 に反映した
- 未確認: ほかのプロセスが開いているファイルの書き換えと、低い頻度の `index.lock` 競合
- 詳細: [progress/01-research-results.md](progress/01-research-results.md)
- `aim`・`icw`: Windows では再現しない（2026-12-20、`test_registered_cli_versions.py` の 24 件すべて通過）。WSL でも通過済み。失敗を見た macOS では未確認

## 実行中に判明した変更

- 上書きする変更が無いとハーネスのセットアップが落ちるので、`rough/real-hooks.py` に `--allow-empty` を足した（フックのコードは変えていない）
- Windows の実機で動くエージェントが、ユーザーの代わりに実行した

## 進め方

- 06 で `rough/real-hooks.py` を `maintenance/scripts/tests/real_hooks.py` へ移す。06 は 01 の完了を待つので、01 は `rough/` のパスのまま流してよい。
- **実行主体**: Windows・macOS での実行はユーザー（WSL からは本物の Windows の lefthook・PowerShell 経路を流せない）。原因の切り分けと、後続ステップへの反映はメインのエージェント。
- **TODO化**: 「Windows でハーネスを流す」「`aim`・`icw` を再現する」「結果を後続ステップへ反映する」の 3 項目。直すものが出たら、それが 02〜06 のどれにも入らなければ `07-*.md` を足し、概要の実装ステータスとステップ一覧にも足す。
- `aim`・`icw` がどの環境でも再現しなければ、ラフプランの該当項目は解消済みとして結果に書くだけで終える。
