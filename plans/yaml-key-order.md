---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] YAML の重複キー検査と、一覧 2 つの昇順ソート・順序検査

# YAML の重複キー検査と一覧のソート 実装プラン

## やること

1. 追跡中の YAML に同じマッピング内の重複キーがあれば、pre-commit と CI で失敗させる。
2. `registry/repo-tools.yaml` の `tools` をキー名で、`registry/local-configs.yaml` の `local_configs` を `path` で昇順に並べ替える。
3. この 2 つの順序と、`local_configs` の `path` の重複を、同じ検査で調べる。自動修正はせず、違反した項目と入れるべき位置を表示する。

目的は、追加場所を迷わなくすること、複数の端末・エージェントが末尾に追記して起きるマージ競合を減らすこと、重複登録を見落とさないこと。全 YAML の一律ソートはしない。

## 読むべきファイル・実行推奨Grep

**検査の書き方と配線を揃えるため（優先度: 高）**

- 読む: `maintenance/scripts/check/check_local_configs.py` — 検査関数と `main()` の分け方、エラー出力の形
- 読む: `maintenance/scripts/precommit/__main__.py` の `CHECK_TASKS`・`select()`・`main()` — タスクの glob と、コミット元（`PRECOMMIT_ORIGIN`）の渡り方
- 読む: `maintenance/scripts/repo_git.py` の `scoped_staged_files()`・`tracked_files()` — フック中はコミット元のステージ済みだけ、CI では全リポジトリを対象にするため
- 読む: `maintenance/scripts/tests/test_check_local_configs.py` — テストの粒度

**並べ替えの影響を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/repo_tools/load.py` の `parse_repo_tools()` — ファイルの記載順のまま返す
- 読む: `maintenance/scripts/plugin_meta/generate/generate_registry_compat.py` — ルートの `repo-tools.yaml` は `registry/` の逐語コピー
- Grep: `local_configs|repo-tools` を `maintenance/scripts` で — 記載順や先頭の項目に依存する処理が無いことの再確認

## 触るファイル

- 新規: `maintenance/scripts/check/check_yaml_keys.py` — 重複キーの検査と、宣言した一覧の順序検査
- 新規: `maintenance/scripts/tests/test_check_yaml_keys.py`
- 変更: `maintenance/scripts/precommit/__main__.py` — `CHECK_TASKS` に `yaml-keys-check` を追加（glob は `**/*.yaml`・`**/*.yml`）
- 変更: `maintenance/scripts/justfile` — 手動実行用の `yaml-keys-check`
- 変更: `.github/workflows/umbrella-check.yml` — 全リポジトリを対象に検査を実行し、テストを既存の pytest の行に足す
- 変更: `registry/repo-tools.yaml`・`registry/local-configs.yaml` — 並べ替えと、先頭コメントに順序の規則を 1 行
- 生成: ルートの `repo-tools.yaml` — 生成スクリプトで作り直し、並べ替えと同じコミットに入れる（手編集しない）
- 変更: 「ルール更新ポイント」の文書

## 決定事項

| 決定                                                                                                                             | 理由                                                                                                                                                                 |
| -------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ソートするのは「同じ種類の項目が並ぶ、名前で引く一覧」だけ。今回は上の 2 つ                                                      | 一覧では追加位置が一意になる利点が大きい。項目の中は `id`・`title` などを先頭に置く意味の順のほうが読みやすいので、慣習にとどめて検査しない                          |
| `device-setup.yaml`・`models.yaml` は対象外                                                                                      | 必須/任意、simple/daily/complex などの見出しコメントで分類している                                                                                                   |
| `ai-tools.yaml`・`meta_field.yaml` は対象外                                                                                      | 記載順が README の生成やサイトへ渡す一覧の順になる                                                                                                                   |
| `repo-workflows.yaml`・`lefthook.yml`・CI の YAML は対象外                                                                       | 手順・実行順を表す                                                                                                                                                   |
| yamllint は入れず、自前の検査 1 つにまとめる                                                                                     | 順序検査はリスト項目の `path` が基準で、yamllint の `key-ordering`（マッピングのキーだけ）では書けない。重複キーも PyYAML のノード木で調べられ、依存を増やさずに済む |
| 順序の対象は検査スクリプト内の定数で宣言する                                                                                     | 対象は 2 つだけ。増えたら `registry/` への移動を検討する                                                                                                             |
| 順序は大文字小文字を区別する文字コード順（Python の `sorted()`）                                                                 | ロケールや OS で結果が変わらない。`.codex/...` などのドット始まりが先頭に来る                                                                                        |
| 順序は厳密な昇順とし、同じ値が並んでも違反にする                                                                                 | `local_configs` はリストなので、同じ `path` が 2 件あっても重複キー検査にかからない。既存の `check_local_configs.py` も調べていない（現状の重複は 0 件）             |
| 重複キー検査の対象は、フック中はコミット元のステージ済み YAML、フック外（`hook_origin()` が None）は `tracked_files()` の全 YAML | `scoped_staged_files()` はフック外では全リポジトリのステージ済みを返すだけなので、CI で使うと 0 件のまま成功する                                                     |
| 順序検査は、registry の 2 ファイルが対象に入っているときだけ行う                                                                 | 常に読むと、サブモジュールのコミットが、アンブレラで編集中の registry の違反で止まる                                                                                 |
| 自動修正はしない                                                                                                                 | PyYAML で読んで書き戻すとコメントと書式が失われる                                                                                                                    |

## 注意点・落とし穴

- 重複キーは `yaml.safe_load` の結果では検出できない（後の値で黙って上書きされる）。`yaml.compose_all` のノードを調べる。複数ドキュメントのファイルと独自タグも、この方法なら値を組み立てずに読める。マージキー `<<` は重複として数えない。
- 2026-12-20 に追跡中の YAML 182 ファイル（サブモジュール込み）を調べ、重複キーも構文エラーも 0 件だった。除外リスト無しで始められる。読めない YAML は検査の失敗として扱う。
- 並べ替えでは、項目に付いたコメントを一緒に動かす（`agentflow` の `install` の上のコメントなど）。
- 並べ替えは検査の追加とは別のコミットにする。先に並べ替え、次に検査を入れると、途中のコミットで検査が落ちない。
- ルートの `repo-tools.yaml` は pre-commit が作り直しても自動ではステージされない（`stage_fixed` の対象は元からステージ済みのファイルだけ）。残すと CI の生成物の差分検査で落ちる。並べ替えたら `maintenance/scripts` で `uv run python -m plugin_meta.generate.generate_registry_compat` を実行し、一緒にステージする。
- registry のコミットでは `umbrella_only` の生成タスクが選ばれるため、`skills`・`tools`・`agent-compat`・`workflow` に未コミットの変更や gitlink とのずれがあると preflight で止まる。先に状態を確かめる。
- YAML の削除だけのコミットでもタスクは起動する。対象 0 件は成功で終える。フック外で、追跡中だが作業ツリーに無いファイルは飛ばす。
- 並べ替えの前後で内容が同じことを確かめる。`tools` は読み込んだ辞書の比較、`local_configs` はリストなので `path` をキーにした辞書へ変換してから比較する（件数も比べる）。
- 見た目が変わるのは `skill-tools tools list` の表示順と、一括インストールの実行順。ツール間の依存は各パッケージの定義が持ち、`load.py` も順序を保証しないと明記しているので問題ない。`skills-site` と `tools-site` は読み込み時に名前で並べ替えるため変わらない。
- `plans/precommit-followups/` は `precommit/__main__.py` と `registry/local-configs.yaml` の先頭コメントを、`plans/ai-logs-serverless/05-cutover-and-retire.md` は `registry/local-configs.yaml` の項目を変える予定。順序の依存は無いが、同時に進めると競合しうるので、着手前に両プランの `status` を見る。

## ルール更新ポイント

- `maintenance/docs/repo-ssot-pattern.md`: ソートする一覧の基準（名前で引く一覧だけ。分類・手順・表示順に意味があるものはしない）と、対象の 2 つ
- `maintenance/docs/lefthook-automation.md`: 「現在の `pre-commit` が自動でやっていること」に検査を 1 行
- `maintenance/docs/repo-tools-config.md`: ツール追加手順に既にある「アルファベット順を維持」を、「文字コードの昇順・検査あり」に直す（現状の `tools` は順不同で、文書だけでは守られなかった）
- `maintenance/docs/ai-tools-config.md`: `plugins` の「アルファベット順を維持」は慣習として残し、検査の対象外であることを書く
- `maintenance/scripts/AGENTS.md`: `check/` のスクリプト一覧に `check_yaml_keys.py` の役割と呼び出し元
- `maintenance/docs/repo-layout.md`: 「ローカル設定ファイル」に「`path` の昇順の位置に入れる」

## 進め方

- **実行主体**: メインエージェント単独。触るファイルは多いが、新規は検査 1 本とそのテストだけで、残りは数行の追記と並べ替えなので単一ファイルのプランにした。
- **TODO化**: (1) 2 ファイルの並べ替えと同一性の確認、(2) 検査・テスト・配線・文書、の 2 コミット。
- **検証**: 新しいテストと既存の `test_precommit_main.py`・`test_precommit_boundary.py` が通ること、全リポジトリへの実行が 0 件で終わること、重複キー・順序違反・`path` の重複をわざと入れると失敗すること、削除だけのコミットで成功すること。

## 完了記録

- **完了範囲**: 2 つの一覧の並べ替え（`0d9e95e`）と、`check_yaml_keys.py`・テスト・pre-commit・CI・just レシピ・文書 6 件の更新。
- **検証結果**: 並べ替えの前後で `tools` 24 件・`local_configs` 32 件の内容が一致した。新しいテストと `test_precommit_main.py`・`test_precommit_boundary.py`・`test_check_local_configs.py` の計 62 件が通った。追跡中の YAML 182 ファイルへの実行は違反 0 件。registry の写しに重複キー・順序違反・`path` の重複を入れると失敗した。削除だけがステージされた状態での成功は、テスト用リポジトリで確認した。
- **計画との差分**: 差分なし。
