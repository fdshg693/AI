---
type: Plan Step
status: implementing-done
---

# Step 1: systemd --user タイマーと WSL の挙動の事前調査

## やること

Step2 のユニットファイルの中身と `systemctl --user` の操作手順、Step3 に書く WSL の前提を決めるため、systemd の公式ドキュメント（man ページ）と WSL の公式ドキュメントを調べ、この WSL（Ubuntu 24.04、systemd 255、`/etc/wsl.conf` に `[boot] systemd=true`、linger は無効）で実測して確かめる。結果は「要約 + 参照 URL」でこのファイルの「調査結果」に書き、Step2・Step3 の本文へ反映する。

## 調査観点

**スケジュールの変換（優先度: 高）**

- `daily` / `weekly` を `OnCalendar=` に書く形（`*-*-* HH:MM:00`、`Mon,Wed *-*-* HH:MM:00`）。タイムゾーンはローカル時刻でよいか。`systemd-analyze calendar` で次回の発火時刻を確かめる
- `Persistent=true` の意味（止まっている間に逃した回を 1 回だけ実行するか、まとめて何回か）と、状態ファイルの置き場所（`~/.local/share/systemd/timers/stamp-*.timer`）。ユニットを消しても状態ファイルが残り、同じ名前で作り直したときにすぐ追い実行されるか。削除時に消すべきか
- `interval` の書き方。`OnActiveSec=` + `OnUnitActiveSec=` で「初回はタイマー有効化から N 分後、以降は前回起動から N 分ごと」になるか。launchd（初回ロードから指定周期の経過後に初回発火）と揃うか。`OnUnitActiveSec=` だけだと初回が発火しない点の確認。`Persistent=` が monotonic タイマーに効かないこと
- `AccuracySec=` の既定（1 分）のままでよいか。`RandomizedDelaySec=` は付けない前提でよいか
- 実行中に次の回が来たときの挙動（同じ `.service` が起動中なら新たには起動しない、で launchd・schtasks と揃うか）

**ユニットファイルと名前（優先度: 高）**

- ユーザーマネージャーがユニットを探すディレクトリ。`XDG_CONFIG_HOME` はユーザーマネージャー側の環境（`systemctl --user show-environment`）の値が効くので、CLI のシェルの値と違うときにどうするか（`~/.config/systemd/user/` に固定するか）
- `enable` に要る `[Install] WantedBy=timers.target` と、`timers.target.wants/` に作られるリンク。`disable` に失敗してファイルだけ消したときにリンク切れが残るか
- ユニット名に使える文字と長さの上限。`automation-timer-<sha256 の 16 進 64 桁>.service` / `.timer` が通るか
- `ExecStart=` の引数の書き方。空白・日本語・`"`・`\`・`%`（指定子）・`$`（環境変数展開）を含むパスを 1 引数ずつ渡す quote と escape の規則。生成した行から引数列を読み戻せる形にできるか（launchd の `_read_plist` のように、置いてあるファイルからジョブ名を取り出して管理形式か検証するため）
- `Type=oneshot` にするか `simple` にするか。`TimeoutStartSec=`（oneshot の既定の起動タイムアウト）でジョブが打ち切られないか。ジョブの `timeout_seconds` はランナーが持つので systemd 側は無制限（`infinity`）にしてよいか
- `Environment=PATH=…` の要否。ユーザーマネージャーの既定の PATH（`systemctl --user show-environment` で実測）
- 停止（`systemctl --user stop`）のときのシグナルと `KillMode=`（既定 `control-group`）。ランナーの子孫まで止まるか。`automation timer run` に `--launch-agent` 相当の `handle_sigterm` が要るか
- `systemd-analyze --user verify <file>` で生成ファイルを検証できるか（テストやデバッグで使えるか）

**systemctl の操作と状態の読み取り（優先度: 高）**

- 作成・更新: ファイルを書く → `daemon-reload` → `enable --now <timer>`。更新時に `restart <timer>` が要るか、実行中の `.service` が止まるか
- 削除: `disable --now <timer>` → 実行中の `.service` の停止 → ファイル削除 → `daemon-reload`。順序と、存在しないユニットへの操作の終了コード。`disable --now <timer>` だけでは実行中の `.service` が止まらないので、削除・更新のときに止めるか（launchd の `bootout` は実行中のジョブも止める）
- 「登録済みで有効」を判定する方法（`is-enabled` / `is-active` の終了コード・出力、または `show -p LoadState,ActiveState,UnitFileState,FragmentPath,NeedDaemonReload`）。ファイルを書き換えたが `daemon-reload` していない状態を `NeedDaemonReload=yes` で検出できるか。ファイルはあるが有効でない（= 修復の対象）をどう判定するか。`FragmentPath` で同名ユニットの登録元を確かめられるか
- ユーザーマネージャーに接続できないとき（systemd が無い・`DBUS_SESSION_BUS_ADDRESS` が無い・`sudo` 実行）の `systemctl --user` の終了コードとメッセージ。`scheduler_backend()` で早めに検出する方法
- `list-timers` の出力（README の確認手順に使う）

**WSL と linger（優先度: 中）**

- WSL の systemd の有効化条件（`/etc/wsl.conf` の `[boot] systemd=true`）と、Ubuntu 24.04 の既定
- WSL のシェルを全部閉じたとき、ユーザーマネージャーとディストリビューションがいつ止まるか（`instanceIdleTimeout` 等）。`loginctl enable-linger` で何が変わるか（WSL が動いている限りタイマーが発火し続けるか、WSL 自体は止まるか）
- WSL が止まっている間に逃した daily/weekly の回が、次に WSL を起動したとき `Persistent=true` で実行されるか（実測は Step3 でもよい）
- 素の Linux のサーバーでログインしていない間も発火させるには linger が要ること

## 調査結果

2026-12-15 にこの WSL（systemd 255.4、TZ=Asia/Tokyo、linger 無効）で一時ユニットを作って実測し、man ページと Microsoft Learn で裏を取った。生データと判断の詳細は [progress/01-research-results.md](progress/01-research-results.md)。

- **置き場所**: ユーザーマネージャーの環境には `XDG_CONFIG_HOME` が無く、`systemd-analyze --user unit-paths` の先頭（制御用を除く）が `~/.config/systemd/user`。`~/.config/systemd/user/` に固定し、読み込み元は `FragmentPath` で確かめる
- **スケジュール**: `OnCalendar=*-*-* HH:MM:00` / `Mon,Wed *-*-* HH:MM:00` はローカル時刻で解釈される（`systemd-analyze calendar` で確認）。`interval` は `OnActiveSec=` + `OnUnitActiveSec=` で「有効化から N 分後に初回、以降は前回起動から N 分ごと」になる（実測）。`Persistent=` は `OnCalendar=` だけに効く（man）。`AccuracySec=` の既定は 1 分で、その範囲でずれる
- **Persistent の状態ファイル**: `~/.local/share/systemd/timers/stamp-<unit>.timer`。有効化時に現在時刻で作られ、新規ジョブは追い実行されない。`disable --now` でもユニットファイル削除でも消えず、古い状態ファイルが残ったまま同じ名前で作り直すとすぐ 1 回実行される（実測）。逃した回が複数でも実行は 1 回
- **重複起動**: 実行中に時刻が来ても新たには起動しない（man）。ただし `OnUnitActiveSec=` は起動時刻からの相対なので、実行が周期より長いと終了直後に 1 回起動する（実測）
- **ExecStart**: 引数をすべて `"…"` で囲み、`\`→`\\`、`"`→`\"`、`%`→`%%`、`$`→`$$` にすれば、空白・日本語・`;`・`@`・`-` で始まる値を含めて 1 引数ずつ渡る（実測）。C 形式のエスケープ（`\t` など）が効くので `\` の escape は必須
- **Type**: `oneshot` の `TimeoutStartSec=` は既定で無効（`infinity`、実測・man）。実行中の `ActiveState` は `activating`
- **停止**: `KillMode=control-group`・SIGTERM で、ランナーと子孫（別セッションの子も）に SIGTERM が届く（実測）。`handle_sigterm` は要らない。`disable --now <timer>` では実行中の `.service` は止まらないので、`stop <service>` が別に要る。止めた `.service` は `failed`（`Result=signal`）になる
- **状態の判定**: `show -p LoadState,ActiveState,UnitFileState,FragmentPath,NeedDaemonReload` で判定できる。書き換え後 `daemon-reload` 前は `NeedDaemonReload=yes`（実測）。存在しないユニットは `show` が終了コード 0 で `LoadState=not-found`、`disable` は 1、`stop` は 5
- **接続できないとき**: バスに接続できないと `systemctl --user` は終了コード 1、`Failed to connect to bus: …`。`systemctl --user show -p Version` で早めに検出できる
- **名前・検証**: `automation-timer-<64 桁>.service` は 89 文字で上限 255 に収まり、`systemd-analyze --user verify` も通る
- **WSL**: Ubuntu（`wsl --install`）は systemd が既定。systemd のサービスは WSL を起こし続けず、シェルを全部閉じると既定 15 秒（`instanceIdleTimeout`）でディストリビューションが止まる。linger はユーザーマネージャーをログインなしで起動・維持するだけで、WSL 自体は止まる。素の Linux でログアウト中も発火させるには linger が要る

## 進め方

- **実行主体**: メイン。Web 調査は `web-lookup` スキル（man ページ・Microsoft Learn）。実測はこの WSL で、一時ユニット（`automation-timer-research-*`）を作って行い、終わったら消す。
- **TODO化**: ステップ全体を 1 項目。要約をこのファイルに書き、Step2・Step3 の本文を更新してから完了にする。
