---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-research-systemd-wsl.md](01-research-systemd-wsl.md) — systemd --user タイマーと WSL の挙動の事前調査
- [x] [02-systemd-backend.md](02-systemd-backend.md) — `backends/systemd.py` の実装と `sync.py`・`cli.py` への組み込み、テスト
- [ ] [03-docs-and-wsl-check.md](03-docs-and-wsl-check.md) — README・AGENTS.md・設定例の Linux 対応と WSL 実機確認

# automation timer の Linux（WSL）対応 実装プラン - 概要

> ラフプラン: [rough/01-initial-idea.md](rough/01-initial-idea.md)。2026-12-15 にユーザーが「案1 systemd --user のタイマー」「対象は WSL と素の Linux の両方」に決定。

## 要件

- `automation timer sync` / `list` が Linux（WSL を含む）で動き、有効なジョブを systemd のユーザーインスタンス（`systemctl --user`）のタイマーへ登録・更新・修復・削除する。
- 差分の計算は既存の `sync.plan` を使い、Linux 固有の処理は新しいバックエンド 1 つに閉じ込める。Windows・macOS の挙動は変えない。
- systemd が動いていない Linux（WSL で `systemd=true` が無いなど）では、原因が分かるエラーで止める。
- README に「Linux で登録する」節を Windows・macOS と同じ粒度で足し、WSL での前提（systemd・linger・WSL が止まっている間は発火しない）を書く。

## 実装ステップ

1. [01-research-systemd-wsl.md](01-research-systemd-wsl.md) — systemd のタイマー・ユニットの書き方と WSL の挙動の事前調査（メインで Web 調査 + この WSL で実測）
2. [02-systemd-backend.md](02-systemd-backend.md) — `backends/systemd.py` の新規作成、`sync.scheduler_backend()`・`cli.py` の対応 OS の追加、`tests/timer/test_systemd.py`
3. [03-docs-and-wsl-check.md](03-docs-and-wsl-check.md) — README・AGENTS.md・`timer.example.yaml`・`workflow/README.md` の更新と、この WSL での実機確認

## 主要な決定事項

| 決定                                                                                                                                                                                                                                    | 理由                                                                                                                                                                                        |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux は systemd --user のタイマー（`.service` + `.timer`）で登録する。crontab・WSL から schtasks への登録は採らない                                                                                                                    | `Persistent=true` で止まっている間に逃した daily/weekly の回を後から実行でき、launchd の挙動に近い。素の Linux でも動く（ラフプランの案1）                                                  |
| ユニットファイルはユーザーマネージャーが読む `~/.config/systemd/user/`（ユーザーマネージャーの環境に `XDG_CONFIG_HOME` が無いので固定。Step1 で確認）に置き、名前はジョブ名の SHA-256 から作る（launchd の `agent_label` と同じ考え方） | ジョブ名にはユニット名に使えない文字（空白・日本語）が入りうる。ハッシュにすれば衝突と文字種の問題を同時に避けられ、既存のジョブ名の規則を変えずに済む                                      |
| 差分検出は「生成したユニットファイルの内容」と「置いてあるファイルの内容」を比較する（`Registered.definition` に 2 ファイル分の内容を入れる）                                                                                           | launchd の plist と同じ方式で `sync.plan` をそのまま使える。systemd から設定を読み戻す必要がない                                                                                            |
| 同期の直列化・1 件の失敗で止める方針は launchd と同じにする（`continue_on_error = False`、`flock` のロックファイル）                                                                                                                    | ユニットファイルの書き込みと `daemon-reload` が並行するのを防ぐ。途中まで適用した状態（`.service` だけ残る、reload 前に止まる）は次の同期の修復で直す（既存の設計に合わせる。詳細は Step2） |
| 出力は journald に任せ、ログファイルは作らない                                                                                                                                                                                          | systemd の標準の置き場所で、`journalctl --user -u <unit>` で見られる。ログの置き場所とローテーションを自前で持たずに済む                                                                    |
| launchd のバックエンドは変更しない（ロックなどの共通化もしない）                                                                                                                                                                        | macOS 実機で未確認のコードを、Linux 対応のために触らない                                                                                                                                    |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照。パスは `workflow/automation/` からの相対パス）

### 新規

- `automation/triggers/timer/backends/systemd.py`
- `tests/timer/test_systemd.py`

### 変更

- `automation/triggers/timer/sync.py`
- `automation/triggers/timer/cli.py`
- `tests/timer/test_timer_cli.py`
- `README.md`
- `AGENTS.md`
- `config/timer.example.yaml`
- `../README.md`（`workflow/README.md`）

## ルール更新ポイント

- `workflow/automation/AGENTS.md`（Step3）: 「時刻トリガー」節に Linux（systemd --user）の登録先・命名・ロック・失敗時の方針を 1 項目足し、「ファイルの分担」表に `backends/systemd.py` を足す。
- `workflow/automation/README.md`（Step3）: 「Linux で登録する」節と「Linux の復旧」節を足す。

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
