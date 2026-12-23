# Step 3 の実機結果

2026-12-23、Windows 11、Claude Code 2.1.354、`haiku`。起動の引数と判定は [Step 1](01-research-results.md) と同じ `dontAsk`・`stream-json`。スラッシュコマンドで起動し、各条件 1 回（`powershell.exe` の PowerShell だけ 2 回）。

起動時の注入があるスキルは、注入が `dontAsk` で拒否されて始まらない。そこで `allowed-tools` は変えず、注入の行だけを外したコピーを scratchpad に作って試した。

| スキル                      | コマンド                                                         | シェル     | 変更後 | 変更前 |
| --------------------------- | ---------------------------------------------------------------- | ---------- | ------ | ------ |
| `pr-agent-docs`             | `python "<dir>/download_pr_agent_docs.py" --help`                | PowerShell | 許可   | 拒否   |
| `pr-agent-docs`             | 同上                                                             | Bash       | 許可   | 拒否   |
| `openrouter-docs`           | `python <dir>/extract_doc_section.py --help`                     | PowerShell | 許可   | 拒否   |
| `searching-playwright-docs` | `uv run "<dir>/search_playwright_docs.py" --help`                | PowerShell | 許可   | 試さず |
| `gh-pr`                     | `python "<dir>/pr-actions.py" --help`、`git ls-remote --get-url` | PowerShell | 許可   | 試さず |
| `web-lookup`                | `uv run --project <dir> web-lookup --help`                       | PowerShell | 許可   | 試さず |
| `ja-proofreading`           | `pnpm --dir <dir> root`                                          | PowerShell | 許可   | 試さず |
| `using-playwright-cli`      | `npx --version`                                                  | PowerShell | 許可   | 試さず |
| `sharing-browser-with-user` | `node <dir>/scripts/profiles.mjs config`                         | PowerShell | 許可   | 試さず |
| `sharing-browser-with-user` | `powershell.exe ... -File <dir>/scripts/notify-user.ps1 ...`     | PowerShell | 拒否   | 試さず |
| `sharing-browser-with-user` | 同上                                                             | Bash       | 許可   | 試さず |
| `review`                    | `uv run <dir>/uncommitted_report.py --help`                      | PowerShell | 許可   | 試さず |
| `review`                    | `uv run <dir>/uncommitted_report.py`（引数なし）                 | 両方       | 拒否   | 試さず |

- 引数なしの拒否は、末尾の ` *` が引数なしにも一致するのは `*` が 1 つだけのとき、という公式の仕様どおり（https://code.claude.com/docs/en/permissions）。`review` の手順のほか、引数なしの起動時の注入もこれに当たる。
- 残りのスキルは同じ形のルールなので、個別には動かしていない。

## 完了記録

- 完了範囲: Step 1〜3 のすべて。
- 検証: 上の表と、変更した `SKILL.md` の frontmatter が YAML として読めること。
- 計画との差分: `okf-spec` と `PowerShell(powershell.exe ...)` を外した。`searching-playwright-docs` の本文は `S="..."` の変数をやめ、完全なコマンドに書き直した。
- 残した課題: 相対パスの 5 件の書き換えと、引数なしのコマンドに一致しないルール。
