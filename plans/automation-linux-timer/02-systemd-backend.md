---
type: Plan Step
status: implementing-done
---

# Step 2: systemd --user バックエンドの実装

> ユニットファイルの中身と `systemctl` の手順は Step1 の調査結果（[01-research-systemd-wsl.md](01-research-systemd-wsl.md#調査結果)）で確定済み。

## 実行中に判明した変更

- Step1 の結果で、ユニットファイルの中身・操作手順・状態の判定・接続確認と root の拒否を確定し、`handle_sigterm` は変えないことにした（「決定事項」の表と箇条書き、「触るファイル」の `cli.py`・`test_timer_cli.py`）。根拠は [progress/01-research-results.md](progress/01-research-results.md)
- 実装で決めた点: `stop <service>` は systemctl 側の待ちに任せてタイムアウト 120 秒（`TimeoutStopSec=` 既定 90 秒より長く）とし、接続確認と root の拒否は `SystemdUserTimers()` の生成時に行う。`.timer` の無い状態の削除は `disable` を呼ばず `stop <service>` だけにする（「注意点」の 1 項目目）。詳細は [progress/02-implementation-notes.md](progress/02-implementation-notes.md)

## やること

`backends/systemd.py` に `Backend` プロトコルを満たす `SystemdUserTimers` を作り、`sync.scheduler_backend()` が Linux で選ぶようにする。`cli.py` のヘルプとエラーメッセージを Linux 対応にする。`tests/timer/test_systemd.py` で `systemctl` を偽物に差し替えて、作成・更新・修復・削除・管理外ファイルの拒否を確かめる。

## 読むべきファイル・実行推奨Grep

**写す元の実装を確認するため（優先度: 高）**

- 読む: `workflow/automation/automation/triggers/timer/backends/launchd.py` — 名前のハッシュ化（`agent_label`）、定義の生成と検証（`build_plist`）、置いてあるファイルの検証と名前の取り出し（`_read_plist`）、`flock` のロック、`apply` の順序。新しいバックエンドはこの形に揃える
- 読む: `workflow/automation/automation/triggers/timer/backends/__init__.py` — `Backend`・`Registered`・`Change` の契約（`definition` は書き込み前に全ジョブ分呼ばれる、`check_new` の意味）
- 読む: `workflow/automation/automation/triggers/timer/sync.py` — `plan` が `status == "unloaded"` を修復、`definition` の不一致を更新にする流れ

**テストの書き方を確認するため（優先度: 高）**

- 読む: `workflow/automation/tests/timer/test_launchd.py` — `FakeLaunchctl` で `subprocess.run` を差し替えるやり方と、`timer_sync.sync` を通したテストの形

**影響範囲を確認するため（優先度: 中）**

- 読む: `workflow/automation/automation/triggers/timer/cli.py` — `scheduler_backend()` の呼び出し箇所、`--launch-agent` と `handle_sigterm` の扱い、`_STATUSES` の表示
- Grep: `Windows と macOS` / `scheduler_backend` / `platform.system` （`workflow/automation` 配下）— 対応 OS を書いているメッセージ・ヘルプの残り
- 読む: `workflow/automation/tests/test_import_boundaries.py` — 新しいモジュールが import の向きの検査に引っかからないか

## 触るファイル

（パスは `workflow/automation/` からの相対パス）

### 新規

- `automation/triggers/timer/backends/systemd.py` — ユニット名の生成、`.service`・`.timer` の内容の生成と検証、置いてあるユニットファイルの読み取り（管理形式の検証とジョブ名の取り出し）、`systemctl --user` の呼び出し、`SystemdUserTimers`
- `tests/timer/test_systemd.py` — 偽の `systemctl` を使ったテスト。`daily`・`weekly`・`interval` の生成内容、作成 → 変更なし → 更新 → 無効化で削除、ファイルはあるがタイマーが無効（修復）、管理形式でないファイル・名前とハッシュが合わないファイルの拒否、systemd に接続できないときのエラー、ExecStart の引数に空白・日本語・`%`・`$`・`"`・`\` を含む場合の往復、改行・制御文字を含むジョブ名の拒否、`.service` だけ残った状態の修復、`NeedDaemonReload=yes` の修復

### 変更

- `automation/triggers/timer/sync.py` — `scheduler_backend()` に `Linux` を足す。エラーメッセージの対応 OS を更新
- `tests/timer/test_timer_cli.py` — `test_unsupported_os_rejects_scheduler_commands` は `"Linux"` を未対応 OS として「Windows と macOS」のエラーを期待しているので、未対応 OS の例を `"FreeBSD"` などに変え、メッセージの期待値も更新する。`test_run_enables_sigterm_handling_only_for_launch_agent` の `("Linux", False, False)` はそのまま（Linux では SIGTERM を扱わない）
- `automation/triggers/timer/cli.py` — Typer の `help`・各コマンドの docstring の対応 OS に Linux（systemd）を足す。`run` の `--launch-agent` と `handle_sigterm` は変えない（`KillMode=control-group` がジョブの子孫まで SIGTERM を送るため）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 理由                                                                                                                                                                                                                                                                                                                                                                  |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ユニット名は `automation-timer-<sha256(ジョブ名) の 16 進>` 、`.service` と `.timer` は同じ名前                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | ジョブ名の文字種をユニット名の制約から切り離す。接頭辞で管理対象を見分け、ほかのユーザーユニットに触れない                                                                                                                                                                                                                                                            |
| 書く順は `.service` → `.timer`、消す順は `.timer` → `.service`。`registrations()` は、管理形式の `.service` だけがある状態を `unloaded`（修復の対象）として返す。`.timer` だけがある、内容が管理形式でない、ファイル名とジョブ名のハッシュが合わない場合はエラーで止める                                                                                                                                                                                                                                                                                                                            | 作成・削除の途中で落ちて残るのは `.service` だけになり、ジョブ名も `.service` の `ExecStart=` から読めるので、次の同期で自動で直せる（概要の方針どおり）。`.timer` だけの状態は手作業でしか起きないので、launchd と同じく推測で消さない（復旧手順は Step3 の README に書く）                                                                                          |
| `status` は `systemctl --user show <timer> <service> -p LoadState,ActiveState,UnitFileState,FragmentPath,NeedDaemonReload` で判定する。両ファイルがあり、両ユニットとも `LoadState=loaded`・`NeedDaemonReload=no`・`FragmentPath` が置き場所のファイル、タイマーが `UnitFileState=enabled`・`ActiveState=active` なら `loaded`、そうでなければ `unloaded`。`.service` の `ActiveState` は見ない（実行中は `activating`、止めた後は `failed`）                                                                                                                                                       | `sync.plan` は `unloaded` を修復として扱うので、既存の差分計算をそのまま使える。ファイルの内容が望ましいままでも、`daemon-reload` 前に止まった・手で書き換えた状態を `NeedDaemonReload=yes` で拾って修復する（`is-enabled` では検出できない。Step1 で実測）                                                                                                           |
| `.service` は `[Service] Type=oneshot` と `Environment=PATH=/usr/bin:/bin:/usr/sbin:/sbin` と `ExecStart=` だけ。`TimeoutStartSec=`・`KillMode=` は既定のまま（oneshot は起動タイムアウトが無効、`control-group` で子孫まで止まる）。`Description=` などにジョブ名を書かない                                                                                                                                                                                                                                                                                                                        | ジョブのタイムアウトはランナーが持つ。PATH はユーザーマネージャーの環境（`environment.d` などで変わる）に左右されないよう launchd と同じ固定値にする。ジョブ名は `ExecStart=` の 1 か所だけに置き、escape の対象を増やさない                                                                                                                                          |
| `.timer` は `[Timer]` に、`daily` なら `OnCalendar=*-*-* HH:MM:00`、`weekly` なら `OnCalendar=Mon,Wed *-*-* HH:MM:00`（曜日は `Sun`〜`Sat` に直して週の順に並べる）と `Persistent=true`、`interval` なら `OnActiveSec=<N>min` と `OnUnitActiveSec=<N>min`。どれも `AccuracySec=1s` を付け、`[Install] WantedBy=timers.target`                                                                                                                                                                                                                                                                       | `OnCalendar=` はローカル時刻で解釈される。`Persistent=` は `OnCalendar=` にしか効かない。`interval` は有効化から N 分後に初回、以降は前回起動から N 分ごと（launchd に近い）。`AccuracySec=` の既定 1 分のずれをなくし、Windows・macOS と同じ分に発火させる                                                                                                           |
| ジョブ名に改行・制御文字があれば、このバックエンドの `definition()` で拒否する                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | ユニットファイルは行単位なので、改行で別の設定行を作れてしまう。`config.py` は改行を拒否していないが、Windows・macOS の挙動を変えないためバックエンド側で拒否する                                                                                                                                                                                                     |
| 同期のロックファイルはユニットの置き場所ではなく `~/.local/state/automation/timer-sync.lock` に置く                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | ユニットのディレクトリにユニット以外のファイルを混ぜない                                                                                                                                                                                                                                                                                                              |
| `apply` の手順（1 件ずつ）: 作成は `.service` → `.timer` を書く → `daemon-reload` → `enable --now <timer>`。更新は `disable --now <timer>`（登録済みのとき）→ `stop <service>` → 書き換え → `daemon-reload` → `enable --now <timer>`。修復は内容が違うファイルだけ書き直してから `daemon-reload` → `enable --now <timer>`（有効でない・止まっているタイマーはこれで起動する）。削除は `disable --now <timer>` → `stop <service>` → `.timer` → `.service` を消す → 状態ファイル `~/.local/share/systemd/timers/stamp-<unit>.timer` を消す → `daemon-reload` → `reset-failed <service>`（失敗は無視） | `disable --now <timer>` では実行中の `.service` が止まらないので、launchd の `bootout` に合わせて `stop` を別に呼ぶ。状態ファイルは `disable` でもファイル削除でも残り、同じ名前で作り直すとすぐ追い実行されるので消す（`clean --what=state` はユニットを消した後は使えない）。存在しないユニットへの `disable`・`stop` は非 0 で終わるので、登録が無いときは呼ばない |
| `check_new` は、同じユニット名が `~/.config/systemd/user/` 以外（`/etc/systemd/user/` など）から読み込まれていたら拒否する                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 管理外の同名ユニットを上書き・有効化しない（launchd の「plist のない同名サービス」の拒否に相当）                                                                                                                                                                                                                                                                      |
| `ExecStart=` は `<同期時の Python の絶対パス> -I -m automation.cli timer run -- <YAML の絶対パス> <ジョブ名>`。実行ファイルを含む全引数を `"…"` で囲み、中の `\`→`\\`、`"`→`\"`、`%`→`%%`、`$`→`$$` にする。読み取り時はこの形だけを受け付けて戻し、`_RUN_ARGS` と一致するか確かめる                                                                                                                                                                                                                                                                                                                | 起動する引数は Windows・macOS と同じ。`%` は指定子、`$` は環境変数、`\` は C 形式の escape として解釈されるので、escape しないとパスや名前が書き換わる。quote すれば `;` や `@`・`-` で始まる値も 1 引数として渡る（Step1 で実測）                                                                                                                                    |
| ユーザーマネージャーへの接続を `systemctl --user show -p Version` で確かめ、失敗（`Failed to connect to bus`、終了コード 1）なら systemd --user が動いていない旨と WSL の `systemd=true` を案内して止める。`os.geteuid() == 0` なら拒否する                                                                                                                                                                                                                                                                                                                                                         | `scheduler_backend()` の時点で原因が分かるエラーにする。`is-system-running` は `degraded` でも非 0 なので使わない。root で動かすと root のユーザーマネージャーを探すことになり、ユーザーのジョブを root で動かす要件も無い                                                                                                                                            |
| ユニットファイルは一時ファイルに書いてから置き換える（新規は `os.link`、更新は `replace`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 途中で落ちても半端な内容のユニットを読ませない。launchd の `_write_plist` と同じ                                                                                                                                                                                                                                                                                      |

- `systemctl` の呼び出しにはタイムアウトを付ける（launchd の `_LAUNCHCTL_TIMEOUT` と同じ考え方）。`daemon-reload` は 1 件ごとに呼ぶ（1 件で止める方針なので、書き込み → reload → enable を 1 件で完結させる）。`stop <service>` は実行中のジョブの終了を待つので、タイムアウトは launchd の `_STOP_TIMEOUT` 程度にする（既定の `TimeoutStopSec=` 90 秒より短いと先に打ち切るので、systemctl 側の待ちが終わるまで待てる値にするか、`--no-block` で止めて `ActiveState` を確かめるかを実装時に決める）→ 前者を採り 120 秒にした
- 置き場所は `~/.config/systemd/user/` に固定する（ユーザーマネージャーの環境に `XDG_CONFIG_HOME` が無く、CLI のシェルの値は効かない）。`daemon-reload` 後に `FragmentPath` が置いたファイルと違えば、別の置き場所の同名ユニットが優先されているのでエラーにする
- 実行が周期より長い `interval` ジョブは、並行起動はしないが終了直後に 1 回起動する（`OnUnitActiveSec=` が起動時刻からの相対のため）。挙動として受け入れ、README に書く（Step3）
- `systemd-analyze --user verify <file>` は生成したユニットの手動確認に使える（テストでは呼ばない）
- テストは `systemctl` を実際に呼ばない。CI（Windows・macOS を含む）で動くよう、POSIX 前提のテストは `test_launchd.py` と同じく `skipif` を付ける
- `list` の表示は既存の `_STATUSES`（ロード済み・未ロード）をそのまま使う。systemd の用語（有効・起動中）に合わせて表示を変えるなら、Windows・macOS の表示を変えないよう分岐させる

## ルール更新ポイント

- このステップではルールファイルを変えない。`workflow/automation/AGENTS.md` のファイル分担表と Linux の方針は Step3 でまとめて書く。

## 進め方

- **実行主体**: メイン。後続（Step3）の前提になるコア実装なので委任しない。
- **TODO化**: 「`systemd.py` の生成・検証とテスト」「`SystemdUserTimers` の操作とテスト」「`sync.py`・`cli.py` の組み込み」の 3 項目（1 項目 = 1 コミット）。各項目で `uv run --locked pytest workflow/automation/tests` を通す。
