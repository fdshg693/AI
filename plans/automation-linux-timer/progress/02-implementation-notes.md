# Step2 実装メモ

> [../02-systemd-backend.md](../02-systemd-backend.md) の実行記録。後続の作業指示は Step3 のプラン本文を正とし、ここは参照用。

## 実装した範囲

- `automation/triggers/timer/backends/systemd.py`（新規）: `unit_name`・`build_units`・`.service` の読み取りと検証・`SystemdUserTimers`
- `sync.scheduler_backend()` が `Linux` で `SystemdUserTimers` を返す。未対応 OS のメッセージは「Windows・macOS・Linux（systemd）」
- `cli.py` の Typer の help と `sync`・`list` の docstring に Linux を追加。`run` と `handle_sigterm` は変えていない
- `tests/timer/test_systemd.py`（新規）、`tests/timer/test_timer_cli.py` の未対応 OS の例を `FreeBSD` に変更

## プランに無かった細部の判断

- `stop <service>` のタイムアウトは 120 秒（`_STOP_TIMEOUT`）。`--no-block` + ポーリングより単純で、既定の `TimeoutStopSec=90s` 後に systemd が SIGKILL するまで待てる
- `SystemdUserTimers()` の生成時に root の拒否と `systemctl --user show -p Version` での接続確認を行う。接続失敗時は systemctl の stderr（`Failed to connect to bus: …`）をメッセージに含める（ほかの systemctl の失敗も stderr の最終行を含める。launchctl と違い環境変数を出力しないため）
- `registrations()` は接頭辞 `automation-timer-` で始まるエントリが `<接頭辞><64 桁の 16 進>.(service|timer)` の形でなければエラーにする（drop-in の `.service.d/` なども管理外として止める）
- `.timer` が無い状態（`.service` だけ）の削除は `disable --now <timer>` を呼ばず（存在しないユニットで非 0 になる）、`stop <service>` だけを呼ぶ
- `registrations()` で `FragmentPath` が置き場所以外を指し、かつ `NeedDaemonReload=no` ならエラー。`apply` では `daemon-reload` 後に両ユニットの `FragmentPath` を確かめてから `enable --now` する
- `reset-failed` は失敗を無視（`check=False`）

## 検証

- `uv run --locked pytest workflow/automation/tests`: 206 passed, 1 skipped
- この WSL で `systemd-analyze --user verify` に daily・weekly・interval の生成ユニット（ジョブ名に日本語・`%`・`$`・`"`、YAML パスに空白）を通し、3 件とも終了コード 0
- 実際の `systemctl --user` への登録（sync → 発火 → 削除）は Step3 の実機確認で行う
