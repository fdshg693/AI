---
type: Rough Plan
status: drafting
---

# automation timer の Linux（WSL）対応 ラフプラン

WSL 対応プラン（wsl-compat、完了・削除済み）の総ざらいで見つかった。WSL 対応プランでは扱わず、このプランで別に進める（2026-12-04 にユーザーが決定）。

## 現状

- `workflow/automation` の `automation timer sync` / `list` は、`automation/triggers/timer/sync.py` の `scheduler_backend()` が `platform.system()` で `Darwin`（`backends/launchd.py`、LaunchAgent）と `Windows`（`backends/schtasks.py`、タスクスケジューラの `\Automation\<name>`）だけを選ぶ。Linux では `ValueError: sync と list の対応 OS は Windows と macOS です` で止まる
- `automation timer run`（スケジューラーから呼ばれる 1 回実行）は OS に依存しないので、Linux でも手で cron 等から呼べば動くはず（未確認）
- テスト（`uv run pytest workflow/automation`）は Linux で 185 件通る

## 案

1. **systemd --user のタイマー**（`~/.config/systemd/user/automation-<name>.service` + `.timer`）。`Persistent=true` でスリープ中に逃した回を復帰時に実行でき、launchd の挙動に近い。`systemctl --user daemon-reload` / `enable --now` で登録、`list-timers` で一覧
   - WSL では `/etc/wsl.conf` の `[boot] systemd=true` が要る（Ubuntu 24.04 の既定は有効のはず。要確認）。WSL が起動していない間は発火しない
2. **crontab**（`crontab -l` を読み、管理ブロックだけ書き換える）。どこでも動くが、逃した回の追い実行が無い。`daily`/`weekly` の意味が launchd・schtasks と揃わない
3. **WSL だけ Windows のタスクスケジューラへ登録**（`schtasks.exe` を interop で呼び、`wsl.exe -d <distro> -e …` で `automation timer run` を起動）。WSL を起動していなくても発火する。素の Linux では使えない

## 迷っている点

- 対象は WSL だけか、素の Linux も含めるか（含めるなら 1 か 2。WSL だけなら 3 も候補）
- `backends/` の `Backend` プロトコル（作成・修復・更新・削除、`Registered` の比較）に、systemd のユニットファイルの差分検出をどう載せるか。launchd の plist と同じく「生成した内容を比較」で足りそう
- 登録名の衝突回避（launchd の `agent_label` 相当の命名規約）
- README の「Windows で登録する」「macOS で登録する」と同じ粒度で「Linux で登録する」節が要る。`timer.example.yaml` の Linux 例も

## 次にやること

- 対象範囲（WSL だけか）をユーザーに確認し、案を 1 つに絞って詳細プラン（`00-overview.md`）にする
