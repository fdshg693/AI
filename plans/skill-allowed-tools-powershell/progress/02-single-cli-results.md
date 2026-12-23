# Step 2 の実機結果

2026-12-23、Windows 11、Claude Code 2.1.354。起動の引数は [Step 1](01-research-results.md) と同じ `dontAsk` で、判定も同じく `stream-json` による。

## `inspecting-python-libraries`

スキル名を出さずに、httpx 0.28.1 の `Client.send` の定義場所とシグネチャを尋ねた（`sonnet`）。`--allowedTools` には `Skill` に加えて `Read`・`Grep`・`Glob` を入れた。

| スキル         | 使えるシェル       | 回数 | 結果                                                                      |
| -------------- | ------------------ | ---- | ------------------------------------------------------------------------- |
| 変更前 (1.0.8) | PowerShell だけ    | 4    | 4 回ともスキルが起動し、`pyinspect` は拒否                                |
| 変更後 (1.0.9) | PowerShell だけ    | 4    | 4 回ともスキルが起動し、`pyinspect` が許可され、行番号まで答えた          |
| 変更後 (1.0.9) | Bash と PowerShell | 3    | 2 回は Bash から `pyinspect` を起動して成功。1 回はスキルが起動しなかった |

- 両方のシェルがあると、試した範囲では毎回 Bash が選ばれた。PowerShell を通すため、`--tools` に Bash を入れずに試した。Bash の拒否ルールを使うと PowerShell ツールも無効になる。
- `haiku` では、最初に試した別の質問で 3 回ともスキルが起動しなかった。スキルを名指しした 3 回のうち 1 回は、`; echo "exit=$?"` をつないだ Bash のコマンドが拒否された。

## 残り 6 件

スラッシュコマンドで起動し、副作用の無いコマンドを PowerShell から 1 回実行させた（`haiku`、各条件 1 回）。

| スキル                     | コマンド                                     | 変更後 | 変更前 |
| -------------------------- | -------------------------------------------- | ------ | ------ |
| `claude-cli-use`           | `claude --version`                           | 許可   | 試さず |
| `cline-cli-use`            | `cline --version`                            | 許可   | 拒否   |
| `cursor-cli-use`           | `agent --version`                            | 許可   | 拒否   |
| `interactive-cli-wrapper`  | `icw list`、`agent --version`                | 許可   | 試さず |
| `writing-mermaid-diagrams` | `pnpm dlx @mermaid-js/mermaid-cli --version` | 許可   | 試さず |
| `marp-deck`                | `pnpm dlx @marp-team/marp-cli --version`     | 許可   | 試さず |

- 対照として、許可の無い `pnpm dlx` を `interactive-cli-wrapper` から実行させると拒否された。
- カンマ区切りで並べた `PowerShell(...)` も効いた。
- `agent --version` は許可されたが、PowerShell からは何も出力しなかった。原因は調べていない。
- `cursor-cli-use` は、起動時の注入（`command -v agent ... && NO_OPEN_BROWSER=1 agent status`）が `dontAsk` の権限チェックで止まり、スキルが始まらない。変更前も同じ。上の結果は `--allowedTools` に `Bash` を足して注入を通したもの。
- `cline-cli-use` の注入は、Bash ツールを渡さないと同じように止まった。

## 本文のコマンド例

`@` で始まるパッケージ名と `icw ... -- <コマンド>` の `--` は、引用符なしでも PowerShell 7 からそのまま渡ることを確かめた。ほかに、環境変数の前置や `$(...)` のような Bash だけの書き方は無かった。
