---
type: Plan Step
status: planning-research
---

# Step 5: agent-tooling の通知に WSL バックエンドを足す

> [00-overview.md](00-overview.md) の続き。

## やること

`stop_alert`（Claude）と scenario `notify`（Claude・Codex・Kilo）の通知は、`agent_tooling/notify/__init__.py` のバックエンド表が `win32`・`darwin` だけなので、WSL では `{"ok": False, "mode": "unsupported"}` になり音も窓も出ない。WSL 上で動くエージェントからも Windows のデスクトップに音と視覚通知を出せるようにする。素の Linux（WSL 以外）は今までどおり `unsupported` のままにする。

Windows 版は `winsound`・`winreg`・`tkinter` を Python プロセス内で使う（`notify/windows.py`）ので WSL の Python からは使えない。`powershell.exe`（WSL の interop で起動できることは確認済み）を子プロセスとして起動して鳴らす・出す形にする。

## 読むべきファイル

- 通知の公開 API・バックエンド表・約束事
  - `agent-compat/hooks/agent-tooling/agent_tooling/notify/__init__.py`
  - `agent-compat/hooks/agent-tooling/agent_tooling/notify/AGENTS.md`（OS 表、子プロセスの argv、抑止状態 `state.json` の置き場所）
  - `agent-compat/hooks/agent-tooling/agent_tooling/notify/windows.py`（音の選び方、`_win_spawn_popup` が自分自身を子プロセスで起動してフックを待たせない形）
- 呼び出し側: `agent_tooling/adapters/claude/stop_alert.py`・`adapters/*/notify.py`（`LOCALAPPDATA` を読んで `notify_state_dir` に渡している所）
- ビルドと生成物: `agent-compat/hooks/agent-tooling/justfile`（`generate`・`test`）、`agent_tooling/hooks/generated/`（`from agent_tooling.notify import …` がインライン化される）
- 既存テスト: `agent-compat/hooks/agent-tooling/tests/` の notify 関連

## 触るファイル

- `agent-compat/hooks/agent-tooling/agent_tooling/notify/wsl.py`（新規）: WSL 判定と、`powershell.exe` 経由の音・視覚通知
- `agent-compat/hooks/agent-tooling/agent_tooling/notify/__init__.py`（変更）: バックエンドの選択キーを `sys.platform` から「`wsl` を区別するキー」に変える
- `agent-compat/hooks/agent-tooling/agent_tooling/notify/AGENTS.md`（変更）: OS 表に WSL の行
- `agent-compat/hooks/agent-tooling/tests/`（新規・変更）: WSL 判定とコマンド組み立てのテスト（`powershell.exe` は起動しない）
- `agent-compat/hooks/agent-tooling/tests/test_notify.py`（変更）: `sys.platform` を `"linux"` にすると `unsupported`（`detail=platform=linux`）になる前提のテストが 3 つある（26・37・557 行目付近）。WSL 判定を偽にして固定する
- `agent-compat/hooks/agent-tooling/tests/claude_hooks/test_claude_only_hooks.py`（変更）: 224〜226 行目が `sys.platform in notify._SOUND_BACKENDS` で期待値を決めている。表のキーが変わるので追従する
- `agent_tooling/hooks/generated/*`（再生成）と、インストール先 `.claude/hooks/` 等（`just hooks-install` で更新。直接編集しない）

## 決定事項・注意点／落とし穴

- **着手前に決める（このステップの調査部分）**: 視覚通知の出し方。候補は (a) `powershell.exe` で WinForms の `MessageBox`/`NotifyIcon` のバルーン、(b) Windows のトースト（BurntToast 等の追加モジュール無しで出せるか）、(c) Windows 側の Python で既存の `windows.py` のポップアップを動かす（Windows に Python が要る）。Windows 版のポップアップにあるスヌーズ・消音ボタンを WSL 版でも持つかもここで決める。外部モジュールに頼らない (a) か (b) を優先し、短いスパイクで決めてからこの節を更新する
- WSL 判定は `sys.platform == "linux"` かつ（`WSL_DISTRO_NAME`/`WSL_INTEROP` がある、または `/proc/sys/fs/binfmt_misc/WSLInterop`・`WSLInterop-late` のどちらかがある）。判定は 1 つの関数にまとめ、テストで monkeypatch できるようにする（自動判定のままだと、既存テストが WSL 上でだけ落ちる）。さらに `powershell.exe` が PATH に無ければ `unsupported`（interop 無効の WSL）
- `powershell.exe` の起動は 0.5〜1 秒かかる。フックを待たせないよう、Windows 版と同じく子プロセスを切り離して起動し、出力は捨てる
- 音ファイルを指定された場合は `wslpath -w` で Windows パスに変換して渡す。`\\wsl.localhost\...` の UNC パスを `SoundPlayer` が読めるかはスパイクで確認する
- 抑止状態（snooze/mute）の `state_dir` は `LOCALAPPDATA` 前提。WSL では `LOCALAPPDATA` が無いので、今は「抑止なし」になる。Windows 側と状態を共有するか（`cmd.exe /c echo %LOCALAPPDATA%` → `wslpath`）は、`notify_suppression` が `_POPUP_WINDOWS` にある OS だけで判定している設計と合わせて決める。最初は共有しない（抑止なし）でよい
- `notify/` の約束事（環境変数を読まない、例外を外に出さない、stdout に書かない）を守る。WSL 判定で環境変数を見るのが約束事に反するなら、判定はアダプタ側で行って引数で渡す形を検討する
- 生成物は `agent-compat` サブモジュール内で再生成してコミットし、アンブレラはポインタ更新と `just hooks-install` だけ

## ルール更新ポイント

- `agent-compat/hooks/agent-tooling/agent_tooling/notify/AGENTS.md`: OS 表に WSL（判定方法、`powershell.exe` 経由、抑止状態は未共有）を追加
- `maintenance/docs/hook-distribution.md`: 端末ごとに変わるものの記述に WSL の通知を足す必要があるか確認する

## 進め方

- **実行主体**: メインエージェント。視覚通知の方式を決めるスパイクもメインで行い（実際に WSL から `powershell.exe` を叩いて見え方を確かめる）、見え方の好みはユーザーに確認する。
- **TODO化**: スパイクと方式決定で 1 TODO（この節を更新）、`wsl.py`＋表の差し替え＋テストで 1 TODO、生成・インストール・実セッションでの確認で 1 TODO、AGENTS.md 更新で 1 TODO。
