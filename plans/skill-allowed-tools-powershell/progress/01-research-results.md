# Step 1 の実機結果

2026-12-23、Windows 11、Claude Code 2.1.354、`haiku`。条件ごとに 3 回、すべての条件で 3 回とも同じ結果になった。

## 試験の条件

- `claude -p --plugin-dir <試験用> --setting-sources "" --strict-mcp-config --no-session-persistence --permission-mode dontAsk --allowedTools Skill`。拒否リストは付けていない。
- 親セッションの `CLAUDE*` 環境変数は外して起動した。全回の `init` のツール一覧に `PowerShell` と `Bash` の両方があった。
- 判定は `stream-json` の `tool_use` と `result` の `permission_denials` による。全回で試験用スキルが `Skill` ツールから起動し、指定したシェルが使われた。
- `pyinspect` の対象は `iniconfig==2.0.0`、`x.py` は引数を表示するだけのスクリプト。

## 単体の CLI

| 条件 | `allowed-tools`                             | シェル     | コマンド                                               | 結果 |
| ---- | ------------------------------------------- | ---------- | ------------------------------------------------------ | ---- |
| 0    | なし                                        | PowerShell | `pyinspect --help`、`pyinspect iniconfig==2.0.0`       | 拒否 |
| A    | `Bash(pyinspect *)`                         | PowerShell | 同上                                                   | 拒否 |
| A'   | `Bash(pyinspect *)`                         | Bash       | 同上                                                   | 許可 |
| B    | `Bash(pyinspect *) PowerShell(pyinspect *)` | PowerShell | 同上                                                   | 許可 |
| C1   | B と同じ                                    | PowerShell | `pyinspect --version; pyinspect iniconfig==2.0.0`      | 許可 |
| C2   | B と同じ                                    | PowerShell | `pyinspect iniconfig==2.0.0 \| Select-Object -First 1` | 許可 |
| C2'  | B と同じ                                    | PowerShell | `pyinspect --version; python -c "print(1)"`            | 拒否 |

- 0 と A では、1 つ目のコマンドが拒否された時点で 2 つ目を試さない回があった（2 つ目を試したのは 0 で 1 回、A で 2 回。いずれも拒否）。
- A で拒否された後に Bash へ切り替えた回は無く、3 回ともそのまま終わった。
- C1 の最初の 3 回は、モデルがコマンドを 2 つの呼び出しに分けたので数えていない。「1 つのコマンドとして渡す」と本文に書いてやり直した。

## `${CLAUDE_SKILL_DIR}` を含むルール

コマンドは `python <パス>/x.py arg`。「囲む」はパスを `"..."` で囲んだもの。ルール側は `python "${CLAUDE_SKILL_DIR}/*.py" *` の形。

| 条件             | ルールのシェルと起動元 | ルールのパス       | 本文のパス | 結果 |
| ---------------- | ---------------------- | ------------------ | ---------- | ---- |
| ルール無し       | PowerShell             | —                  | 両方       | 拒否 |
| D                | PowerShell             | 変数、囲まない     | 囲まない   | 許可 |
| D                | PowerShell             | 変数、囲まない     | 囲む       | 拒否 |
| D'               | PowerShell             | 絶対パス、囲まない | 囲まない   | 許可 |
| D'               | PowerShell             | 絶対パス、囲まない | 囲む       | 拒否 |
| E                | Bash                   | 変数、囲まない     | 囲まない   | 許可 |
| E                | Bash                   | 変数、囲まない     | 囲む       | 拒否 |
| 追加             | PowerShell             | 変数、囲む         | 囲む       | 許可 |
| 追加             | PowerShell             | 変数、囲む         | 囲まない   | 拒否 |
| 追加             | Bash                   | 変数、囲む         | 囲む       | 許可 |
| 追加             | Bash                   | 変数、囲む         | 囲まない   | 拒否 |
| `uv run`         | PowerShell             | 変数、囲まない     | 囲まない   | 許可 |
| `uv run`         | PowerShell             | 変数、囲まない     | 囲む       | 拒否 |
| `uv run`（追加） | PowerShell             | 変数、囲む         | 囲む       | 許可 |

変数は本文・ルールとも `C:/Users/...` のように `/` 区切りの絶対パスに置き換わった。

## 確かめていないこと

- 空白を含むパスにスキルがある場合の照合。
- `dontAsk` 以外の権限モード（auto モードなど）。
