---
type: Plan Step
status: planning-research
---

# Step 3: ドキュメントの Linux 対応と WSL 実機確認

> WSL の前提（linger・WSL が止まっている間の扱い）の書き方は Step1 の調査結果で確定させる。

## やること

README に「Linux で登録する」「Linux の復旧」節を足し、AGENTS.md・設定例・`workflow/README.md` の対応 OS の記述を更新する。この WSL で実際に `sync --dry-run` → `sync` → `list` → 発火 → 無効化で削除まで通し、結果を README の確認項目に記録する。

## 読むべきファイル・実行推奨Grep

**揃える粒度を確認するため（優先度: 高）**

- 読む: `workflow/automation/README.md` の「macOS で登録する」「macOS の復旧」「macOS での確認手順」 — Linux の節を同じ粒度・同じ順で書く
- 読む: `workflow/automation/AGENTS.md` の「時刻トリガー」節（52〜53 行目は OS ごとに 1 項目。Linux も同じ形で 1 項目足す）と「ファイルの分担」表

**残っている OS の記述を洗い出すため（優先度: 中）**

- Grep: `macOS` / `Windows と macOS` / `LaunchAgent` （`workflow/automation`・`workflow/README.md`・`workflow/automation/config/timer.example.yaml`）— 対応 OS を列挙している箇所。README の ISSUE トリガー節の「登録は Windows と macOS の手順と同じ」、移行節の旧登録の確認・再登録も含む
- 読む: `workflow/docs/coding-conventions.md` — README・設定例の書き方の規約

## 触るファイル

（パスは `workflow/` からの相対パス）

### 変更

- `automation/README.md` — 冒頭の説明に Linux（systemd --user）を足す。「Linux で登録する」節（前提: systemd が動いていること・WSL では `/etc/wsl.conf` の `systemd=true`・ログアウト中も動かすなら `loginctl enable-linger`。ユニットの置き場所と名前、journald のログの見方、`Persistent=true` による逃した回の扱い、`interval` の初回発火と、更新・修復・WSL の再起動のたびに周期の起点がずれること）。「Linux の復旧」節（ユニット名の求め方、`systemctl --user status`・`journalctl --user -u`・`list-timers`、片方だけ残ったユニットファイルの消し方）。「Linux（WSL）での確認項目」節（確認日と結果）
- `automation/AGENTS.md` — 「時刻トリガー」節に Linux の 1 項目、「ファイルの分担」表に `backends/systemd.py`
- `automation/config/timer.example.yaml` — 冒頭のコメントの対応 OS と、Linux の `command` の例（`/usr/bin/python3` やアンブレラの `.venv/bin/python`）
- `README.md` — 「トリガーとアクション」の説明・mermaid 図・automation の一行説明に Linux（systemd --user）を足す

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                         | 理由                                                                                                               |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| WSL の制約（WSL が止まっている間は発火しない。Windows の起動だけでは WSL は起動しない）は README にはっきり書き、WSL から Windows のタスクスケジューラを使う回避策は書かない | ユーザーが案1（systemd --user）を選んだ。回避策を足すとこのプランの範囲を超える                                    |
| 実機確認はこの WSL で、テスト用の YAML（全ジョブが確認用のもの）を使う                                                                                                       | `sync` は渡した YAML に無い管理ユニットを削除する。本番の `config/timer.yaml` を使うと確認用以外の登録に影響しうる |

- 確認項目の例: `interval` 1 分のジョブを登録して `list-timers` と journald で発火を見る／終了コード 23 のジョブで `systemctl --user show -p ExecMainStatus` が 23 になる／`timeout_seconds` 超過で 124／`enabled: false` で `.service`・`.timer` が両方消える／YAML の `command` を同期せずに変えて次の回に反映される／WSL を `wsl --shutdown` してから起動し直したとき、逃した daily の回が `Persistent=true` で実行されるか
- 確認が終わったら、確認用のユニットが残っていないこと（`systemctl --user list-unit-files 'automation-timer-*'`）を確かめる

## ルール更新ポイント

- `workflow/automation/AGENTS.md`: 上記のとおり、Linux の方針とファイル分担を追記する。
- `workflow/README.md`: automation の一行説明を更新する（新しいフォルダの追加ではないので、`AGENTS.md`・`CLAUDE.md` の新設は不要）。

## 進め方

- **実行主体**: メイン。実機確認はユーザーの WSL 上の systemd を操作するので、確認用 YAML の内容を見せてから `sync` を実行する。`wsl --shutdown` はこの WSL で動くエージェントごと止まるので、ユーザーに Windows 側で行ってもらい、再起動後にエージェントが `journalctl --user` などで結果を確かめる。
- **TODO化**: 「ドキュメント・設定例の更新」「WSL 実機確認と結果の記録」の 2 項目（1 項目 = 1 コミット）。
