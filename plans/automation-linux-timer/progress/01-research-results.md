# Step1 調査: 詳細結果メモ

> [../01-research-systemd-wsl.md](../01-research-systemd-wsl.md) の実行で得た実測の生データと判断の根拠。後続の作業指示は Step2・Step3 のプラン本文を正とし、ここは参照用。

## このファイルの位置づけ

Step1 の要約はプラン本体の「調査結果」に置いた。ここには、その要約の元になった実測の出力（抜粋）と、要約から Step2・Step3 の決定へつなげた理由を残す。Step2・Step3 の実装者は原則読まなくてよい。

## 環境

- Ubuntu 24.04 on WSL2、`systemd 255 (255.4-1ubuntu8.18)`、`/etc/wsl.conf` に `[boot] systemd=true`、`loginctl show-user` は `Linger=no`、TZ は Asia/Tokyo
- `systemctl --user show-environment` の PATH: `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games:/usr/local/games:/snap/bin:/snap/bin`。`XDG_CONFIG_HOME` は無い
- 実測は `automation-timer-research-*` の一時ユニットで行い、終わったらユニットファイル・`timers.target.wants/` のリンク・状態ファイルを消した（`systemctl --user list-unit-files 'automation-timer-*'` が 0 件）

## 読んだページ

- https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html — `Persistent=`（`OnCalendar=` だけに効く、逃した回は起動時に即時 1 回）、`AccuracySec=`（既定 1min）、起動中のユニットは再起動しない
- https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html — `Type=oneshot` は `TimeoutStartSec=` が既定で無効、`ExecStart=` の `;` の扱い、`$$`
- https://www.freedesktop.org/software/systemd/man/latest/systemd.syntax.html — quote と C 形式の escape
- https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html — ユニット名は接尾辞込みで 255 文字以内、`%%`
- https://www.freedesktop.org/software/systemd/man/latest/loginctl.html — `enable-linger`（起動時にユーザーマネージャーを起動し、ログアウト後も残す）
- https://learn.microsoft.com/en-us/windows/wsl/wsl-config — `[boot] systemd`、`.wslconfig` の `vmIdleTimeout`（60000ms）・`instanceIdleTimeout`（15000ms、-1 で自動停止なし）
- https://learn.microsoft.com/en-us/windows/wsl/systemd — 「systemd services will NOT keep your WSL instance alive」

## 実測の抜粋

### ExecStart の quote と escape

```ini
ExecStart=/usr/bin/python3 -I …/argv.py "a b" "日本語" "100%%" "$$HOME" "q\"x" "back\\slash" 'single "dq"' plain
```

→ 受け取った引数: `["a b", "日本語", "100%", "$HOME", "q\"x", "back\\slash", "single \"dq\"", "plain"]`

```ini
ExecStart="/usr/bin/python3" "-I" "…/argv.py" ";" "a;b" "tab\there" "@x" "-y"
```

→ `[";", "a;b", "<TAB>", "@x", "-y"]`。実行ファイルも quote してよく、quote した `;` は区切りにならない。`\t` はタブに変わるので、`\` は必ず `\\` にする。`systemd-analyze --user verify` は両方とも終了コード 0。

### interval（`OnActiveSec=1min` + `OnUnitActiveSec=1min`、90 秒 sleep する oneshot）

```text
22:42:06 enable --now
22:43:07 start   ← 有効化から 1 分後に初回
22:44:39 end / start ← 22:44:07 の回は起動中なので重ねず、終了直後に 1 回起動
```

### Persistent と状態ファイル

- `enable --now` の直後に `stamp-<unit>.timer` が現在時刻で作られる（新規ジョブの追い実行は起きない）
- 状態ファイルの時刻を前日に戻して `restart <timer>` → すぐに `.service` が 1 回起動（`LastTriggerUSec` が更新）
- `disable --now` 後も状態ファイルは残る。前日の時刻の状態ファイルを残したままユニットファイルを消し、同じ名前で作り直して `enable --now` → すぐに 1 回起動した
- `systemctl --user clean --what=state <timer>` は停止中のタイマーなら状態ファイルを消せたが、ユニットファイルを消した後は使えない。Step2 では削除時に状態ファイルを直接消す方を採った（順序に依存しない）

### 状態の読み取り・存在しないユニット

| 状態                                | 結果                                                                                                       |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 有効なタイマー                      | `LoadState=loaded`、`ActiveState=active`、`SubState=waiting`、`UnitFileState=enabled`                      |
| ファイルを書き換え・reload 前       | `NeedDaemonReload=yes`（`is-enabled` は `enabled` のまま。`is-enabled` では検出できない）                  |
| `.service` 単体（`[Install]` 無し） | `UnitFileState=static`                                                                                     |
| oneshot の実行中                    | `.service` が `ActiveState=activating`、`SubState=start`                                                   |
| 存在しないユニット                  | `show` は終了コード 0 で `LoadState=not-found`。`is-enabled`/`is-active` は 4、`disable` は 1、`stop` は 5 |
| `disable --now <timer>`（実行中）   | タイマーは `inactive`/`disabled` になるが `.service` は `activating` のまま                                |
| 続けて `stop <service>`             | 終了コード 0。`.service` は `failed`、`Result=signal`、`ExecMainStatus=15`                                 |

`disable` で `timers.target.wants/` が空になると、ディレクトリごと消える。

### 停止時のシグナル

Python の親（SIGTERM ハンドラあり）が `/bin/sh` の子と `sleep` の孫を起動した `.service` を `stop` → 親と子の両方に SIGTERM が届き、`sleep` も残らなかった。`KillMode=control-group` は cgroup 内の全プロセスへ送るので、ランナーが `start_new_session=True` で別セッションにしたジョブも止まる。launchd では `--launch-agent` の `handle_sigterm` でランナーがジョブのプロセスグループを止める必要があったが、systemd では不要と判断した（ランナー自身が SIGTERM で終わるため、その回の結果は記録されない。Windows と同じ扱い）。

### 接続できないとき

```text
$ env -u XDG_RUNTIME_DIR -u DBUS_SESSION_BUS_ADDRESS systemctl --user show -p Version
Failed to connect to bus: No medium found          (終了コード 1)
$ env XDG_RUNTIME_DIR=/nonexistent DBUS_SESSION_BUS_ADDRESS=unix:path=/nonexistent/bus systemctl --user show -p Version
Failed to connect to bus: No such file or directory (終了コード 1)
```

接続できるときは `Version=255.4-1ubuntu8.18` を返す。`is-system-running` は `degraded` でも非 0 を返すので、接続確認には使わない。`sudo` の実測はパスワードが要るため行っていない（root で動かすと root のユーザーマネージャーを探すことになるので、Step2 では実行ユーザーが root なら拒否する）。

## WSL の挙動（文書から）

- systemd のサービス・タイマーは WSL のインスタンスを起こし続けない。シェルや Windows から起動したプロセスが全部終わると、`instanceIdleTimeout`（既定 15 秒）でディストリビューションが、`vmIdleTimeout`（既定 60 秒）で VM が止まる
- そのため WSL では「WSL が動いている間だけ発火し、止まっている間に逃した daily/weekly の回は、次に起動してユーザーマネージャーがタイマーを起動したとき `Persistent=true` で 1 回実行される」と見込む。ここは `restart` での追い実行から推測したもので、`wsl --shutdown` を挟んだ実測は Step3 で行う
- linger はユーザーマネージャーをログインなしで起動・維持する。WSL では、シェルを開かずに起動されたとき（Windows から `wsl -e` でコマンドだけ動かすなど）にもタイマーを動かす意味があるが、WSL 自体を起こし続けはしない

## プラン本文への反映

- Step2（[../02-systemd-backend.md](../02-systemd-backend.md)）: ユニットファイルの中身、`systemctl` の手順（作成・更新・削除・修復）、状態の判定、接続確認と root の拒否、`handle_sigterm` を変えないことを決定事項に反映し、`status` を `ready` にした
- Step3（[../03-docs-and-wsl-check.md](../03-docs-and-wsl-check.md)）: README に書く WSL の前提（自動停止・linger の効果・`Persistent=true`・interval の重なり）と、`wsl --shutdown` を挟む確認項目を反映し、`status` を `ready` にした
