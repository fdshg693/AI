---
type: Plan Step
status: implementing-done
---

# Step 4: 未 checkout のサブモジュールを `local-configs-check` の対象から外す

> [00-overview.md](00-overview.md) の続き。

## やること

`registry/local-configs.yaml` の項目のうち、`.gitmodules` にあるが checkout されていない（deinit した、または未初期化の）サブモジュールの配下にあるものを、`local-configs-check` の検査から外す。今は所有者の判定（`repo_git.owner()`）がアンブレラに落ち、アンブレラの `.gitignore` で判定されて「gitignore されていない」「example が追跡されていない」と誤検知する。

## 読むべきファイル・実行推奨Grep

**誤検知の経路を確かめるため（優先度: 高）**

- 読む: `maintenance/scripts/check/check_local_configs.py` の `find_violations()`・`check()` — 実ファイル（未追跡・ignore）、example（追跡）、`allow_tracked`（古い宣言）の 3 つが誤検知しうる
- 読む: `maintenance/scripts/repo_git.py` の `submodule_paths()`（`.git` があるものだけ）、`submodule_urls()`（`.gitmodules` の全部）、`owner()`、`ignored_files()`、`tracked_files()`

**テストの組み方を確かめるため（優先度: 中）**

- 読む: `maintenance/scripts/tests/test_check_local_configs.py` の `test_check_reads_submodule_index_with_prefix` — 本物のサブモジュールを作るテスト。ここに `git submodule deinit` する版を足す
- 読む: `maintenance/scripts/tests/test_repo_git.py` — `repo_git` に関数を足すならここに足す

## 触るファイル

### 変更

- `maintenance/scripts/repo_git.py` — `.gitmodules` にあって checkout されていないサブモジュールのパスは、既にある `missing_submodules()` で取れる（device-setup の Step 2 で追加）。パスがそれらの配下かの判定は、`check/check_device_setup.py` の `_under()` をここへ移して共用する
- `maintenance/scripts/check/check_local_configs.py` — `check()` で、未 checkout のサブモジュール配下の `local_configs`・`allow_tracked` の項目を除いた `Config` で `find_violations()` を呼ぶ。除いた件数を標準エラーに 1 行出す
- `maintenance/scripts/tests/test_check_local_configs.py` — deinit したサブモジュールの配下の項目で違反が出ないこと、checkout し直すと従来どおり検査されることのテスト
- `maintenance/scripts/tests/test_repo_git.py` — 足した関数のテスト

## 決定事項・注意点／落とし穴

| 決定                                                                                                   | 理由                                                                                                                                                                                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 未 checkout のサブモジュールの配下は飛ばす。gitlink のコミット（git オブジェクト）から読む形にはしない | 未 checkout のサブモジュールは手元にオブジェクトが無いことが多く、読めない。その中のファイルを手元でコミットすることも無い                                                                                                                                                                                 |
| 飛ばした件数を出す                                                                                     | 手で `just local-configs-check` を流したときに、deinit したまま CI に任せていることに気づけるように。CI（`umbrella-check.yml`）は `submodules: recursive` で全部 checkout するので、CI では何も飛ばさない。フック経由では `commit.py` が成功したジョブの出力を見せないので、この行は見えない（それでよい） |
| 判定は `find_violations()` の外（`check()`）で `Config` を絞る                                         | `find_violations()` は git に触らない純粋関数で、単体テストがそれに依存している                                                                                                                                                                                                                            |

- `deny_patterns` の検査は追跡中のファイルだけを見るので、未 checkout のサブモジュールの配下には何も出てこない。変更不要
- サブモジュールの中のサブモジュール（入れ子）は今の `.gitmodules` には無い。入れ子は考えない
- 未初期化（`git submodule update --init` 前）と deinit は、どちらも `<path>/.git` が無い状態で同じに扱える

## 実行中に判明した変更

- `_under()` は公開の関数にするので `repo_git.under_any()` という名前にした。`check/check_device_setup.py` も変更した
- ハーネス（`rough/real-hooks.py`）の `not_checked_out` の期待値を「1 回でコミットが通る」に直した。`commit.py` と違い生の `git commit` なので、飛ばした件数の行が出ることも確かめる
- 詳細: [progress/04-implementation-notes.md](progress/04-implementation-notes.md)

## ルール更新ポイント

- `registry/local-configs.yaml` の先頭コメント: 「checkout されていないサブモジュールの配下の項目は手元の検査では飛ばし、CI で検査する」を 1 行足す
- `maintenance/docs/repo-layout.md` の「ローカル設定ファイル」に同じ趣旨の記述があれば揃える（無ければ足さない）

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: ステップ全体を 1 項目（1 コミット）。
