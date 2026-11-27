---
type: Plan Step
status: planning-breakdown
---

# Step 1: 台帳とイベント記録のモジュール

## やること

プロジェクト台帳 `projects.json` とイベント記録 `events.jsonl` を読み書きする `skill_tools/projects/` パッケージを作る。この段階では既存のコマンドからは呼ばない（Step2 で呼ぶ）。

- `ledger.py`: スコープ（project の絶対パス、または `global`）の登録・最終確認時刻の更新・削除・一覧。
- `events.py`: 1 行 1 イベントの追記と全件の読み出し。イベントは時刻・`kind`（`skill` / `hook`）・操作（`install` / `reinstall` / `update` / `remove` / `adopt`）・ID（スキルは canonical ID、フックは hook id × agent）・スコープの種類（`project` / `global` / `store`）とルート（project のときだけ）・方式（copy / link）・source の識別子（local はパスでなく `local`、GitHub は owner/repository）。各操作の記録の規則は Step2。
- 保存場所の解決を `config` に足す（`global_state_dir()`・`store_dir()` と同じ `_state_home()` を使う）。

## 読むべきファイル・実行推奨Grep

**既存の状態ファイルの書き方に揃えるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/install/store.py` の `_load_referrers` / `_write_referrers` / `_lock` — schema version 付き JSON の検証、symlink 拒否、一時ファイル→rename、ロックの取り方。台帳はこれと同じ流儀にする
- 読む: `tools/skill-tools/skill_tools/config/__init__.py` の `_state_home()` / `global_state_dir()` / `store_dir()` — `SKILL_TOOLS_HOME` と OS ごとの既定
- 読む: `tools/skill-tools/skill_tools/install/installer.py` の `_project_install_lock` — ロックの実装（台帳用に再利用できるか）

**テストの書き方を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/tests/conftest.py` — `SKILL_TOOLS_HOME` を一時ディレクトリへ向ける fixture の有無
- 読む: `tools/skill-tools/tests/test_store.py` — referrers の破損・新しい schema の扱いのテスト

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/projects/__init__.py` — 公開する関数の再エクスポート
- `tools/skill-tools/skill_tools/projects/ledger.py` — `projects.json` の読み書き
- `tools/skill-tools/skill_tools/projects/events.py` — `events.jsonl` の追記・読み出し
- `tools/skill-tools/tests/test_projects_ledger.py` / `test_projects_events.py`

### 変更

- `tools/skill-tools/skill_tools/config/__init__.py` — `projects_ledger_path()` / `events_path()` を追加

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                              | 理由                                                                                                       |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 台帳は schema version 付きの JSON 1 ファイル、イベントは JSON Lines の追記                                                                                                                                                                        | 台帳は小さく全体を書き直せる。イベントは増え続けるので追記だけにし、書き直しによる取りこぼしと競合を避ける |
| イベントの追記はロックを取らず、1 行を 1 回の `write` で書く（`O_APPEND`）                                                                                                                                                                        | 1 行が小さく、同時実行でも行が混ざらない。ロックの順序（store → project）に新しいロックを増やさない        |
| 台帳の更新は専用ロックを取り、プロジェクトのロックを手放した後に行う。ロックファイルは状態ディレクトリ直下の `projects.lock` と明示し、`_project_install_lock` は流用しない（流用するとロックの場所が `<状態ディレクトリ>/.skill-tools/` になる） | 既存の「store と project のロックを同時に持たない」規約に、3 つ目のロックを重ねない                        |
| パスは `Path.resolve()` 後の絶対パスを、Windows では大文字小文字を無視して同一判定する                                                                                                                                                            | 同じプロジェクトが `C:\` と `c:\` で二重登録されるのを防ぐ（`fs_links.same_path` を流用）                  |
| 読めない・壊れた・新しい schema の台帳は、書き込み側は警告して何もしない、`projects` コマンドはエラー（終了コード `2`）                                                                                                                           | Step2 の「記録の失敗でコマンドを失敗させない」と、利用者が台帳を直接見るときは問題を隠さないことの両立     |

- 落とし穴: `events.jsonl` は肥大化する。サイズでのローテーションは入れず、`projects prune` に「イベントを圧縮する」オプションを付けるかは Step3 で判断する（集計に要るのは件数だけなので、古いイベントを ID ごとの件数に畳める）。
- 落とし穴: テストで実ホームの状態ディレクトリへ書かないよう、`SKILL_TOOLS_HOME` を必ず一時ディレクトリに向ける。

## ルール更新ポイント

なし（利用者向けの説明は Step3 でまとめて書く）。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「ledger＋テスト」「events＋テスト」の 2 項目。
