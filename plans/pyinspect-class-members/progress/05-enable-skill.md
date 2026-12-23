# Step 5: スキルの導入と、使えることの確認

2026-12-23、Windows。

## 導入

- `skill-tools skills sync --dry-run` は追加 1 件だけで、削除は無かった。
- `sync` の後、`skills installed` に 1.0.8 で載り、`.claude/skills/` の中身は元のスキルと一致した。
- `skill-tools doctor` は必須の不足が 0 件で、このスキルと `pyinspect` に関する項目は出ない。

## 別プロセスでの確認

リポジトリルートで `claude -p`（permission mode は `auto`）を起動し、スキル名も `pyinspect` も出さずに、httpx 0.28.1 の `AsyncClient.build_request` が `timeout` を省略されたときの処理を、配布されているソースで確かめるよう頼んだ。`--allowedTools` で `Bash(pyinspect *)`・`Read`・`Grep`・`Glob`・`Skill` を許可した。試したのは 1 回。

- 最初の操作で `inspecting-python-libraries` が選ばれた。
- `pyinspect httpx==0.28.1 --symbol ...` が動き、継承元の `BaseClient.build_request`（`_client.py:340-389`）が出た。
- その範囲を含むソースを読み、`_client.py:371-377` を根拠に答えた。拒否された操作は無い。

## 気づいた点

`pyinspect` は Bash ではなく PowerShell から起動された。スキルの `allowed-tools` は `Bash(pyinspect *)` だけなので、この起動は事前許可の対象にならない。確認を求めるモードでの挙動は試していない。`skill-tools feedback add` で残し、スキルは直していない。

## 完了記録

- 完了範囲: Step 1〜5 のすべて。
- 検証結果: Step 5 は上のとおり。Step 4 までの実パッケージでの確認は [04-verification.md](04-verification.md)。
- 計画との差分: Step 5 は差分なし。
