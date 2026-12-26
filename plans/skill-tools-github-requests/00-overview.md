---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  01-archive-reads: done
  02-lazy-submodule-trees: done
  99-wrap-up: todo
---

# skill-tools の GitHub source を未認証でも使えるようにする 実装プラン - 概要

## 要件

- `GITHUB_TOKEN` が無い端末で、`skills install` と `templates install` を合わせて 5 回以上続けて実行できる（未認証の API 上限は 1 時間に 60 回）。
- `skills install task-tracker` と `templates install plans` が、それぞれ 20 秒以内に終わる（今は 69 秒と 83 秒）。
- 導入されるファイルの中身・記録される commit・終了コードは変えない。ファイルが欠けたまま成功することもない。
- 対象外: 端末をまたぐ・実行をまたぐキャッシュ、GitHub 以外のホスト、`tools install` の GitHub 対応。

## 実装ステップ

1. [01-archive-reads.md](01-archive-reads.md) — ファイルの中身を、1 件ずつの blob API ではなくリポジトリごとの書庫（tar.gz）から読む
2. [02-lazy-submodule-trees.md](02-lazy-submodule-trees.md) — サブモジュールの tree を、参照されたものだけ取得する
3. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

測定の生データ: [progress/00-measurements.md](progress/00-measurements.md)

### API の回数の見込み

どちらの列も commit 1 回を含む。書庫のダウンロードは API の枠に数えられない。

| コマンド                      | 今  | Step 1 の後 | Step 2 の後 | Step 2 の後に 1 時間で実行できる回数 |
| ----------------------------- | --- | ----------- | ----------- | ------------------------------------ |
| `skills install task-tracker` | 164 | 11          | 7           | 8                                    |
| `templates install plans`     | 196 | 11          | 8           | 7                                    |
| `hooks list`                  | 14  | 11          | 3           | 20                                   |

## 主要な決定事項

| 決定                                                                               | 理由                                                                                                                                             |
| ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| ラフの案 A（書庫）を採る                                                           | API の枠を使わず、10 リポジトリ全部でも約 13 MB・約 10 秒だった。10 リポジトリの全 blob が tree の sha と一致した                                |
| 案 B（`raw.githubusercontent.com`）は採らない                                      | GitHub は未認証の raw にも制限をかけると告知しており、数値は公開していない。140 件を個別に取るので、その制限に近づきやすい                       |
| 案 C（端末へのキャッシュ）は今回入れない                                           | A と遅延取得で要件を満たす。キャッシュは置き場所・掃除・壊れたときの扱いが増える。要ると分かったら別のプランにする                               |
| 一覧の正本は tree API のまま残し、書庫は中身を読むためだけに使う                   | 書庫にはサブモジュールの commit が入らず、`export-ignore` のファイルは黙って抜ける。tree があれば欠落に気づける                                  |
| 書庫のファイルは git の blob sha を計算して tree と照合し、合うものだけ使う        | `.gitattributes`（`eol`・`export-subst`）で中身が変わることがある。照合すれば、今と同じバイト列だけが導入される                                  |
| サブモジュールの tree を取れないことは、`SourceError` を継承しない新しい例外で表す | `except SourceError` の多くは「ファイルが無い」と読み替える。同じ例外で遅延させると、テンプレートの無い index を成功として書くなど、失敗が隠れる |
| 書庫が使えないファイルは、今の blob API で読む                                     | 書庫の取得に失敗しても、トークンがある端末では今と同じに動く                                                                                     |

## 変更/新規ファイル一覧

パスは `tools/skill-tools/` から。各ステップに役割を書く。

### 新規

- `skill_tools/source/github_archive.py`
- `tests/test_github_archive.py`

### 変更

- `skill_tools/source/__init__.py`・`skill_tools/models.py`・`skill_tools/projects/fleet.py`
- `skill_tools/feedback/versions.py`・`skill_tools/cli/needs_notice.py`・`skill_tools/cli/__init__.py`（tree を取れないときの扱い）
- `skill_tools/cli/templates_cmd.py`・`skill_tools/cli/templates_bundle.py`・`skill_tools/cli/status_cmd.py`（説明文とコメントだけ）
- `tests/conftest.py`・`tests/test_source_catalog.py`・`tests/test_templates_catalog.py`・`tests/test_templates_install.py`・`tests/test_index_search.py`・`tests/test_hooks_catalog.py`・`tests/test_fb.py`・`tests/test_needs.py`・`tests/test_projects_recording.py`・`tests/test_upstream.py`
- `docs/safety.md`・`docs/index-and-search.md`・`docs/needs.md`・`docs/hooks.md`・`docs/cli-reference.md`（生成物）
- `CHANGELOG.md`・`pyproject.toml`
- `registry/repo-hooks.yaml`（アンブレラ。コメントだけ）

## ルール更新ポイント

- `tools/skill-tools/docs/safety.md`（Step 1・2）: GitHub source の取得方法（書庫・照合・blob API への切り替え・サブモジュールの遅延取得）と、「tree を取れない」を「ファイルが無い」と扱わない規約。`tools/skill-tools/AGENTS.md` がこのファイルを取り込んでいるので、AGENTS.md は変えない。

## 進め方

- **実行主体**: メインエージェントが `steps` の順に進める。2 つのステップは同じクラスを変えるので並行させない。
- 変更は `tools/` サブモジュールの中。サブモジュールでコミットしてから、アンブレラのポインタを更新する。
- 版を上げると、ポインタ更新のコミットで pre-commit が `uv.lock` を作り直してステージする。コミットの前に、`uv.lock` に無関係な差分が無いことを確かめる。
