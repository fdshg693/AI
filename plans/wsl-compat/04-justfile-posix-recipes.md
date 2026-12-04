---
type: Plan Step
status: planning-breakdown
---

# Step 4: PowerShell 専用の just レシピを Linux でも動かす

> [00-overview.md](00-overview.md) の続き。

## やること

`set windows-shell` だけを設定し、本文を PowerShell 構文で書いているレシピは、Linux/macOS では `sh` で実行されて壊れる。また `set shell` は全 OS に効くので、そこに Windows のパスを書いた justfile は Linux で全レシピが動かない。次を Unix でも動くようにする。

| ファイル                           | レシピ                                                | PowerShell 依存                                                                                                                                                                 |
| ---------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `justfile`                         | `infra-validate`（102 行目）                          | `> $null`                                                                                                                                                                       |
| `site/skills-site/justfile`        | `infra-validate`（40 行目）                           | `> $null`                                                                                                                                                                       |
| `site/skills-site/justfile`        | `azure-set-openrouter-key`（60〜62 行目）             | `$env:`、`Write-Error`、`Write-Host`                                                                                                                                            |
| `docs/integrations/justfile`       | `skill-tools-local`・`skill-tools-git`（31・35 行目） | `; if ($LASTEXITCODE -eq 0) {...}`                                                                                                                                              |
| `workflow/playwright-app/justfile` | `env`（18 行目）・`clean`（50〜51 行目）              | `Test-Path`・`Copy-Item`・`Get-ChildItem`・`Remove-Item`                                                                                                                        |
| `docs/integrations/justfile`       | `cline-personal-info`（72 行目）                      | `& "C:/Program Files/Git/bin/bash.exe" -c …`                                                                                                                                    |
| `infra/ai-logs/justfile`           | 全レシピ（1 行目）                                    | `set shell := ["C:/Program Files/Git/bin/bash.exe", "-uc"]`。加えて `@python …`（76・80・157・163・167 行目）。`env-install`／`env-purge` は WSL を対象にした機能なので特に優先 |

あわせて `maintenance/docs/justfile-conventions.md` の「このリポジトリは Windows 前提」を改め、今後の追加で同じことが起きないようにする。

## 読むべきファイル

- 既存の OS 出し分けの書き方: `justfile` の `[unix]` レシピ（`openrouter-site-deploy` など、shebang で bash を使う形）
- 規約: `maintenance/docs/justfile-conventions.md`
- 他の justfile に同種の記述が無いかの再確認 Grep: `rg -n '\$null|\$env:|\$LASTEXITCODE|Test-Path|Copy-Item|Remove-Item|Get-ChildItem|Write-(Host|Error)|set shell|bash\.exe|C:/|^\s*@?python ' -g justfile`
- `infra/ai-logs/justfile` が Git Bash を `set shell` にした理由（README・コミット履歴）。Windows で PowerShell に戻すと壊れる事情があるなら、`set windows-shell` に Git Bash を指定する形を検討する

## 触るファイル

- `justfile`（変更）
- `site/skills-site/justfile`（変更、`site` サブモジュール）
- `docs/integrations/justfile`（変更）
- `workflow/playwright-app/justfile`（変更、`workflow` サブモジュール）
- `infra/ai-logs/justfile`（変更、`infra` サブモジュール）
- `maintenance/docs/justfile-conventions.md`（変更）
- `maintenance/docs/index.md`（再生成。`justfile-conventions.md` の frontmatter `description` に `set windows-shell` が入っており、変えたら索引の生成スクリプトで作り直す）

## 決定事項・注意点／落とし穴

- 直し方は 2 通りに分ける。(a) 両方のシェルで同じ意味になる書き方にできるものはそうする — `A; if ($LASTEXITCODE ...) { B }` は just が行ごとに終了コードを見て止まるので 2 行に分ければよい。`> $null` は出力を捨てずに済む書き方（`az bicep build` の `--outfile` に一時ファイル、または出力をそのまま出す）を検討する。(b) PowerShell の cmdlet が要るものは同名の `[windows]` 版と `[unix]` 版を対で置く
- `infra/ai-logs/justfile` の `@python …` は 07 で決めた書き方に合わせる（07 が先に終わっている前提。まだなら `uv run python` にしておき 07 で見直す）
- `powershell.exe`（Windows PowerShell 5.1）は `&&` を解釈しない。両方で動く書き方として `&&` を使わない
- `azure-set-openrouter-key` は秘密値を扱う。Unix 版でも値を表示しない・コマンド履歴やプロセス一覧に残しにくい形を保つ（今の PowerShell 版と同等以上）
- Windows 側の動作は WSL から確認できない。Windows 実機で `just --dry-run <recipe>` と実行（課金・外部変更の無いもの）をユーザーに依頼する TODO を置く
- `azure-*`・`skill-tools-git` は外部へ書き込む／ネットワークから入れる。動作確認は `just --dry-run` と、副作用の無い `infra-validate`・`env`・`clean`・`skill-tools-local` に限る

## ルール更新ポイント

- `maintenance/docs/justfile-conventions.md` の「共通の型」: `set windows-shell` は残しつつ「レシピ本文は sh と PowerShell の両方で通る書き方にする。PowerShell の cmdlet や `$env:` が要るときは `[windows]`/`[unix]` の同名レシピを対で置く」と改める。全 OS に効く `set shell` に Windows のパスを書かない（OS ごとのシェルは `set windows-shell` で指定する）ことも足す。WSL・macOS でも使われることを明記する

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: justfile 1 ファイル = 1 TODO（`infra/ai-logs` を最優先）（サブモジュールのものはサブモジュール内でコミット）、規約の更新で 1 TODO、Windows 実機確認の依頼で 1 TODO。
