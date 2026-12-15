---
type: Plan Step
status: implementing-done
---

# Step 3: フォルダが無い管理エントリを外せるようにする

> [00-overview.md](00-overview.md) の続き。検討の経緯は [rough/01-remove-missing.md](rough/01-remove-missing.md)（案A と案C を採る）。

## やること

- `remove-skills` は、配置先のフォルダ（link 方式ではリンク）が無ければ、manifest からエントリだけを外す。表示は `forget<TAB><id><TAB><path> (directory missing)`、`--dry-run` では `would forget`。stderr に警告を出し、終了コードは 0。
- `sync-skills` の「一覧から外れたスキルを消す」段階も同じ扱いにする。
- `remove-skills --keep-files` を足す。ファイルを残して管理だけを外す。改造する前の正しい手順として docs に書く。
- `update-skills` と `sync-skills --update` は、フォルダが無いエントリを今までどおりエラーにする。ただしメッセージで「戻すなら `--force`、管理から外すなら `remove-skills`」と案内する。copy 方式では `--force` でフォルダごと入れ直せるようにする。

## 読むべきファイル

**削除の流れを確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/install/installer.py` の `execute_remove_locked`・`execute_install_locked`・`recover_transaction` — 検査、journal、`hadTarget` の扱い
- 読む: `tools/skill-tools/skill_tools/install/manifest.py` の `verify_entry`・`verify_link_entry`・`resolve_install_path`
- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_plan_remove`・`_apply_remove`・`_plan_update`・`_command_sync`

**ストアの参照と既存テストを確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/install/store.py` の `remove_referrers` と `gc`
- 読む: `tools/skill-tools/tests/test_cli.py` の `test_remove_ignores_unmanaged_files_and_refuses_managed_drift`・`test_update_refuses_missing_managed_file_unless_forced`、`tests/test_link_install.py` の remove 系

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/install/manifest.py` — 「配置先が無い」を他の drift と区別して返す手段
- `tools/skill-tools/skill_tools/install/installer.py` — エントリだけ外す経路、`--force` でのフォルダの復元
- `tools/skill-tools/skill_tools/cli/skills.py` — 表示・`--keep-files`・案内
- `tools/skill-tools/tests/test_cli.py`・`test_installer.py`・`test_link_install.py`・`test_skills_sync.py`・`test_store.py`
- `tools/skill-tools/docs/commands.md`・`docs/safety.md`・`CHANGELOG.md`・`pyproject.toml`（マイナーを上げる）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — 改造するときは先に `--keep-files` で外す

## 決定事項・注意点／落とし穴

- 緩めるのは「配置先そのものが無い」場合だけ。途中のシンボリックリンク、リンクが実フォルダに置き換わっている場合、ファイルの改変は、今までどおり止める。
- 「無い」の判定はロックの中でもう一度行う。計画の時点で無かったエントリを `execute_remove` に渡し、その後フォルダが現れていたら、消さずに止める。逆に計画の後で消えたものも、表示と違う結果になるので止める。
- **欠落を許すかは引数で渡し、既定は今のまま（エラー）にする**。`store gc` も `execute_remove_locked` を呼ぶので、関数ごと緩めるとストアの挙動まで変わる。`gc` は今のまま変えず、テストで固定する。
- 無いエントリと有るエントリを 1 回の操作で混ぜられるようにする。無いものは journal の `operations` に入れず、manifest の書き換えだけに含める。今は `zip(current, operations, strict=True)` で対にしているので、組み方も直す。途中で失敗したら、どちらのエントリも manifest に戻る。
- link 方式でリンクが無いと、ストアの場所をリンクから逆引きできない。参照の記録は残し、`store gc` が（リンクの実在を見て）落とすのに任せる。docs に書き、テストで確かめる。
- `--keep-files` は copy 方式だけ。リンクを残すと共有ストアを指す管理外のリンクになるので、link 方式のエントリには終了コード 2 で断る。名前の指定を必須にする（`remove-skills` は省略すると全件が対象で、全スキルが管理から外れてしまう）。drift の検査はしない（改造済みのものを外す操作なので）。
- `--keep-files` で外したスキルが `install_skills` に残っていると、次の `sync-skills` が配置先の衝突で止まる。docs に「一覧からも外す」と書く。
- link 方式のリンクを手で改名すると、元のリンクが無いので `store gc` が猶予の後にストアの実体を消し、改名後のリンクが切れる。docs に「改造するなら先に copy 方式で入れ直す」と書く。
- `--update` なしの `sync-skills` は、一覧に残るスキルのフォルダが消えていても `(no changes)` と出す。挙動は変えず、stderr に欠落の警告と直し方を出す。
- link 方式の `update-skills --force` はリンクを作り直さず、`install-skills --overwrite` を案内する。
- フックの `hooks remove` は対象外。フックは欠落の扱いが別の経路にある。

## ルール更新ポイント

- `tools/skill-tools/docs/safety.md`（このステップ）: drift の検査で止めない例外として書く

## 進め方

- **実行主体**: メイン。
- **TODO化**: (1) `remove-skills`・`sync-skills` での取り外し、(2) `--keep-files`、(3) `update-skills` の案内と復元、の 3 TODO。

## 実行中に判明した変更

- `--keep-files` は `--force` と併用できない（終了コード 2）とした。消すものが無いので意味を持たないため。`docs/commands.md`・`docs/safety.md` に加え、`docs/link-mode-and-store.md` にも改造の手順を書いた。
- skill-tools は 0.17.0、`skill-tools-cli` スキルは 1.2.24。
