---
type: Plan Step
status: implementing-done
---

# Step 4: 事後レビューで見つかった実装の問題

> [00-overview.md](00-overview.md) の続き。指摘の全文は [rough/02-review-findings.md](rough/02-review-findings.md)。行番号は当時のものなので、シンボル名で探す。

## やること

1. **`sync-skills --locked` の見逃し**: 既に入っているスキルを lockfile と比べるとき、配置先の過不足も報告する。これから入れるスキルは、hash に加えて配置先も比べる。`--locked` が通ったら、スキルの配置先と hash については `installed-skills --check-lock` も差分を出さない状態にする。
2. **`mode`・`source` の違い**: `--locked` と `--check-lock` の両方で、スキルの `mode` と `source`（GitHub の ref・commit）だけの違いは注記にとどめ、失敗にしない。
3. **`remove` イベントの数えすぎ**: そのスコープの manifest から canonical ID が無くなったときだけ `remove` を記録する。
4. **`events.jsonl` の同時追記**: 追記の間だけ専用のロックを取る。`events.py` 冒頭の「ロックなし」の説明も直す。
5. **ホームの旧 manifest**: 台帳に project として登録せず、`report` でも数えない。
6. **`sync-skills --all-projects`**: `install_skills` が空で飛ばすスコープでは、journal の復旧を走らせない。
7. **adopt の判定**: リンクになっている `.venv`・`node_modules` などを、実フォルダと同じく無視する。

## 読むべきファイル

**lockfile（1・2）を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/install/lockfile.py` の `check_sync_against_lock`・`compare_lockfiles`・`_differences`
- 読む: `tools/skill-tools/skill_tools/cli/lock_cmd.py`、`cli/skills.py` の `_check_locked`・`_command_sync`・`_plan_install`
- 読む: `tools/skill-tools/docs/lockfile.md`、`tests/test_lockfile.py`

**イベントと台帳（3〜5）を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/recording.py`、`projects/events.py` の `append_event`、`projects/ledger.py` の `_ledger_lock`
- 読む: `tools/skill-tools/skill_tools/projects/report.py` の `count_current`、`projects/fleet.py`（`--all-projects` がホームを飛ばす判定）
- Grep: `SkillChange\("remove"` — 記録の呼び出し元

**adopt（7）を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/install/unmanaged.py` の `directory_hashes`、`install/policy.py` の `DEFAULT_EXCLUDED_DIRECTORIES`

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/install/lockfile.py`・`install/unmanaged.py`
- `tools/skill-tools/skill_tools/cli/skills.py`・`cli/lock_cmd.py`・`cli/recording.py`
- `tools/skill-tools/skill_tools/projects/events.py`・`projects/ledger.py`・`projects/report.py`・`projects/fleet.py`、`cli/status_cmd.py`
- `tools/skill-tools/tests/` — `test_lockfile.py`・`test_skills_sync.py`・`test_projects_recording.py`・`test_projects_events.py`・`test_report.py`・`test_adopt.py`・`test_all_projects.py`
- `tools/skill-tools/docs/lockfile.md`・`docs/projects.md`・`CHANGELOG.md`・`pyproject.toml`（パッチを上げる）

## 決定事項・注意点／落とし穴

- **1**: 比較は `compare_lockfiles` の部品に寄せ、独自の比較を増やさない。配置先の計画は `_plan_install` が表示も兼ねるので、比較に要る配置先の計算だけを先に取り出す。`--locked` の検査は、今までどおり何かを変える前に終える。
- **1**: 保証するのはスキルの配置先と hash だけ。`--check-lock` はフックも比べるが、`sync-skills` はフックを触らないので対象外と docs に書く。
- **1**: lockfile に 2 target、実際は 1 target だけ入っているスキルは、sync では足せない（入れる・入れないを canonical ID 単位で決めるため）。挙動は変えず、エラー文で `install-skills --target <名前>` を案内する。今の案内は `skill-tools lock` での書き直しだけ。
- **1**: これまで通っていた CI の `--locked` が落ちるようになる。誤って通っていたものなので直し、CHANGELOG に明記する。
- **2**: `install_mode` は端末ごとのグローバル設定なので、source の commit も中身と関係なく進む。中身が同じなのに失敗するのは lockfile の目的に合わない。lockfile の形式（記録する項目）は変えない。
- **3**: 判定は `execute_remove` の後の manifest で行う。読み直しに失敗しても警告だけにし、成功した削除をエラーにしない。複数の target のうち一部だけを外したときは何も記録しない（消えたわけではなく、数える意味が無いため）。Step3 で外したエントリも同じ規則で `remove` になる。
- **4**: ロックは全 OS で同じ経路にし、`projects.lock` とは別のファイルにする（台帳の更新と待ち合わせないため）。既存の `_ledger_lock` は POSIX では取れるまで待ち続けるので、そのままは使わず、非ブロッキングの取得を短く（合計 2 秒程度）再試行する。ロックが取れなければ今までどおり警告だけで、コマンドは失敗させない。複数プロセスで同時に追記するテストを足す。Windows での実行はこの環境では確かめられないので、完了記録に「未確認」と書く。
- **5**: 既に台帳に載っているホームの行は、`report`・`status --all-projects`・`installed-skills --unmanaged --all-projects` でも飛ばす。今飛ばすのは変更系の `run_each` だけなので、判定を `fleet.py` に 1 つ置いて共用する。自動では消さない。ホームでの操作はイベントにも記録しない。
- **7**: 除外ディレクトリの名前で判定する。既存の `not policy.include_lines` の条件は流用しない（このリポジトリは include に `uv.lock` があり、効かなくなる）。リンク切れの `.venv` は `files` 側に出るので、その場合もテストする。
- **直さないもの**:
  - 失敗したコマンドで台帳の最終確認時刻が進まないこと — 「成功した操作の時刻」として扱い、`docs/projects.md` に書く。
  - hash が CRLF で変わること、link 方式のストア更新で他プロジェクトの lockfile が書き直されないこと — 中身をそのまま固定する lockfile の限界として `docs/lockfile.md` に書く。
  - `projects prune` での `events.jsonl` の圧縮 — 累計の回数が失われ、サイズも問題になっていない。「圧縮しない」と `docs/projects.md` に書く。

## ルール更新ポイント

- なし（挙動の説明は `docs/` の更新で足りる）

## 進め方

- **実行主体**: メイン。1〜7 はそれぞれ、先に失敗するテストを書いてから直す。
- **TODO化**: (1) lockfile（1・2）、(2) イベント（3・4）、(3) 台帳・sync・adopt（5〜7）、の 3 TODO。コミットごとに版を上げ、CHANGELOG に書く。

## 実行中に判明した変更

- 1: すでに入っているスキルは `--check-lock` と同じ `_differences` で比べ、これから入れるスキルの配置先は `resolve_install_target` だけで求めた（`build_plan` は既存フォルダの検査も兼ねるため使わない）。2 target の不足は該当行の末尾に `install-skills --target <名前> <id>` を出す。
- 5: ホームの行は `ledger_scopes` が状態 `home`（scope なし）として返し、`run_each`・`report`・`status`・`--unmanaged` が同じ判定で飛ばす。`run_each` の個別のホーム判定はそこへ寄せた。
- 6: journal の復旧を `install_skills` の確認の後へ移した（1 プロジェクトでの実行も同じ順）。
- 4: Windows での実行（`msvcrt.LK_NBLCK` での取得と再試行）は**未確認**。Linux で 4 プロセスの同時追記のテストだけ通した。
- skill-tools は 0.17.1（lockfile）・0.17.2（イベント）・0.17.3（台帳・sync・adopt）。
