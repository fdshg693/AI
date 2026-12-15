---
type: Plan Step
status: planning-research
---

# Step 2: systemd --user バックエンドの実装

> ユニットファイルの具体的な書き方・`systemctl` の手順は Step1 の調査結果で確定させる。ここに書いた形は Step1 の前の想定。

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
- `tests/timer/test_timer_cli.py` — `test_unsupported_os_rejects_scheduler_commands` は `"Linux"` を未対応 OS として「Windows と macOS」のエラーを期待しているので、未対応 OS の例を `"FreeBSD"` などに変え、メッセージの期待値も更新する。Linux でも SIGTERM を扱うと Step1 で決まったら `test_run_enables_sigterm_handling_only_for_launch_agent` の `("Linux", False, False)` も直す
- `automation/triggers/timer/cli.py` — Typer の `help`・各コマンドの docstring の対応 OS に Linux（systemd）を足す。Step1 で `handle_sigterm` が要ると分かった場合だけ、`run` の隠しオプションの扱いを変える

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                     | 理由                                                                                                                                                                                                                                                                         |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ユニット名は `automation-timer-<sha256(ジョブ名) の 16 進>` 、`.service` と `.timer` は同じ名前                                                                                                                                                                          | ジョブ名の文字種をユニット名の制約から切り離す。接頭辞で管理対象を見分け、ほかのユーザーユニットに触れない                                                                                                                                                                   |
| 書く順は `.service` → `.timer`、消す順は `.timer` → `.service`。`registrations()` は、管理形式の `.service` だけがある状態を `unloaded`（修復の対象）として返す。`.timer` だけがある、内容が管理形式でない、ファイル名とジョブ名のハッシュが合わない場合はエラーで止める | 作成・削除の途中で落ちて残るのは `.service` だけになり、ジョブ名も `.service` の `ExecStart=` から読めるので、次の同期で自動で直せる（概要の方針どおり）。`.timer` だけの状態は手作業でしか起きないので、launchd と同じく推測で消さない（復旧手順は Step3 の README に書く） |
| `status` は、両ファイルがあり、`NeedDaemonReload=no` で、タイマーが有効かつ起動中なら `loaded`、そうでなければ `unloaded`                                                                                                                                                | `sync.plan` は `unloaded` を修復として扱うので、既存の差分計算をそのまま使える。ファイルの内容が望ましいままでも、`daemon-reload` 前に止まった・手で書き換えた状態を `NeedDaemonReload=yes` で拾って修復する                                                                 |
| ジョブ名に改行・制御文字があれば、このバックエンドの `definition()` で拒否する                                                                                                                                                                                           | ユニットファイルは行単位なので、改行で別の設定行を作れてしまう。`config.py` は改行を拒否していないが、Windows・macOS の挙動を変えないためバックエンド側で拒否する                                                                                                            |
| 同期のロックファイルはユニットの置き場所ではなく `~/.local/state/automation/timer-sync.lock` に置く                                                                                                                                                                      | ユニットのディレクトリにユニット以外のファイルを混ぜない                                                                                                                                                                                                                     |
| 削除のときは `Persistent=` の状態ファイル（`stamp-<unit>.timer`）も消す。削除・更新のときに実行中の `.service` を止めるかは Step1 の結果で決める（既定は launchd に合わせて止める）                                                                                      | 同じ名前で作り直したときに、古い最終実行時刻で追い実行されるのを防ぐ                                                                                                                                                                                                         |
| `check_new` は、同じユニット名が `~/.config/systemd/user/` 以外（`/etc/systemd/user/` など）から読み込まれていたら拒否する                                                                                                                                               | 管理外の同名ユニットを上書き・有効化しない（launchd の「plist のない同名サービス」の拒否に相当）                                                                                                                                                                             |
| `ExecStart=` は `<同期時の Python の絶対パス> -I -m automation.cli timer run -- <YAML の絶対パス> <ジョブ名>`。各引数を quote・escape して書き、読み取り時に同じ規則で戻して `_RUN_ARGS` と一致するか確かめる                                                            | 起動する引数は Windows・macOS と同じ。`%` は指定子、`$` は環境変数として展開されるので、escape しないとパスや名前が書き換わる                                                                                                                                                |
| ユニットファイルは一時ファイルに書いてから置き換える（新規は `os.link`、更新は `replace`）                                                                                                                                                                               | 途中で落ちても半端な内容のユニットを読ませない。launchd の `_write_plist` と同じ                                                                                                                                                                                             |

- `systemctl` の呼び出しにはタイムアウトを付ける（launchd の `_LAUNCHCTL_TIMEOUT` と同じ考え方）。`daemon-reload` は全件の書き込みの後に 1 回だけにするか、1 件ごとにするかは Step1 の結果で決める。1 件で止める方針なので、1 件ごとに書き込み → reload → enable が単純
- `sudo` で実行すると root のユーザーマネージャーに登録されてしまう。`os.geteuid() == 0` なら拒否するかを決める（既定は拒否を推奨。ユーザーのジョブを root で動かす要件は無い）
- テストは `systemctl` を実際に呼ばない。CI（Windows・macOS を含む）で動くよう、POSIX 前提のテストは `test_launchd.py` と同じく `skipif` を付ける
- `list` の表示は既存の `_STATUSES`（ロード済み・未ロード）をそのまま使う。systemd の用語（有効・起動中）に合わせて表示を変えるなら、Windows・macOS の表示を変えないよう分岐させる

## ルール更新ポイント

- このステップではルールファイルを変えない。`workflow/automation/AGENTS.md` のファイル分担表と Linux の方針は Step3 でまとめて書く。

## 進め方

- **実行主体**: メイン。後続（Step3）の前提になるコア実装なので委任しない。
- **TODO化**: 「`systemd.py` の生成・検証とテスト」「`SystemdUserTimers` の操作とテスト」「`sync.py`・`cli.py` の組み込み」の 3 項目（1 項目 = 1 コミット）。各項目で `uv run --locked pytest workflow/automation/tests` を通す。
