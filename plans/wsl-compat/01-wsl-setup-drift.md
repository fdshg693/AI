---
type: Plan Step
status: implementing-done
---

# Step 1: WSL 端末のセットアップずれを解消する

> [00-overview.md](00-overview.md) の続き。

## やること

README の「取得」手順のうち、この WSL 端末で未実行・古いままのものを実行し直す。コードは直さない。手順の不足が分かったら README に足す。終わったら `just links-check` と `just hooks-installed`、フックの実起動を確認し、02 の総ざらいの前提を整える。

1. 作業ブランチの確認: `just branch-status`。プラン作成後の再確認では全サブモジュールが `wsl` ブランチだった。外れているものがあれば、未コミットの変更が無いことを確かめてから `just branch-switch`
2. Git フック: `just sub-hooks-install`（`infra`・`templates`・`mcps`・`experiments` に `.git/modules/<sub>/hooks` が無い）
3. Junction（Linux ではシンボリックリンク）: `just links-sync` → `just links-check` が 0 で終わること
4. エージェントフック: `cp .claude/skill-tools.hooks.example.yaml .claude/skill-tools.hooks.yaml` と、サブモジュール 9 つでも同じコピー（`hooks.install` の中身は Windows 端末と同じでよいか、ユーザーに確認する）→ `just hooks-install && just sub-agent-hooks-install`（`maintenance/docs/hook-distribution.md` は端末を移ったとき `just hooks-update` を案内している。どちらが正しいかを確かめ、README と文書を揃える） → 各 `.claude/settings.json` の `command` が `python3` になったこと、`.codex/hooks.json` も更新されたことを確認
5. ローカル設定: `tools/llm/aim/models.json.example` → `models.json`（README の取得節には `aim2` の手順しか無いので追記する。`registry/local-configs.yaml` には両方宣言済み）、`.mcp.json.example` → `.mcp.json`（必要なら）
6. リポジトリ自前の CLI を WSL 側に入れる: `skill-tools`・`agents-rules`・`textgraph`・`aim` など。`docs/integrations/justfile` の `skill-tools-local` は PowerShell 構文で bash では動かない（Step4 で直す）ので、ここでは中の `uv tool install --editable --force ../../tools/skill-tools` を手で実行する
7. Windows 側に解決されている CLI を WSL 側に入れる: `codegraph`・`playwright-cli`・`pwq`・`pwdo`（必要なら `kilo`・`cline`・`copilot`）を WSL の pnpm グローバルに入れ、`command -v` が `/mnt/c` 以外を指すことを確認する。`codegraph` が Windows 側の pnpm フォルダに置いた Linux 用バンドルの扱いはユーザーに確認する
8. Docker: Docker Desktop の WSL インテグレーションを有効にする（ユーザー操作）。`docker version` でサーバーに繋がること
9. 確認: 新しい Claude Code セッションで SessionStart フックが動くこと（`agent_sessions` の記録が増える）、`just hooks-installed`

## 読むべきファイル

- 手順の正本と、どこまでが端末ごとの作業か
  - `README.md` の「取得」節
  - `maintenance/docs/hook-distribution.md`（`runner: python` の起動名が端末ごとに変わる件、43 行目付近）
  - `maintenance/docs/branch-and-pr-workflow.md`（作業ブランチ名の設定）
  - `maintenance/docs/repo-layout.md` の Junction・ローカル設定ファイル節
- フックの起動名の決め方: `tools/skill-tools/skill_tools/hooks/registrars.py` の `_python_command`
- サブモジュール向けレシピ: `justfile` の `sub-hooks-install`・`sub-agent-hooks-install`

## 触るファイル

- `README.md`（変更）: 「取得」節に WSL の注意を 1〜2 行、`tools/llm/aim/models.json` のコピー手順
- `maintenance/docs/hook-distribution.md`（必要なら変更）: 端末を移ったときの手順を README と揃える
- gitignore 済みのローカル生成物（`.claude/settings.json`、`.claude/skill-tools.hooks.yaml`、各サブモジュールの同名ファイル、`.codex/hooks.json`、`tools/llm/aim/models.json`、`info/exclude`）。コミット対象外

## 決定事項・注意点／落とし穴

- `python` を入れる（`python-is-python3`）ことでは解決しない。フック登録は skill-tools が端末ごとに `python3` を書く設計なので、再生成で直す
- `just branch-switch` の前に全リポジトリの `git status` を確認する。他のエージェント・ユーザーが同時に作業している可能性がある（AGENTS.md）。覚えのない変更は戻さない
- `just sub-hooks-install` で `lefthook install` が失敗するサブモジュールがあれば（lefthook 設定の有無など）、それは 02 の調査対象に回す
- `appendWindowsPath` は切らない（00 の決定事項）。WSL 側に入れて PATH の前方で勝たせる
- Docker Desktop の設定変更・Windows 側のフォルダの掃除はユーザーの環境を変える操作なので、実行前に確認する

## ルール更新ポイント

- `README.md` の「取得」節: 「WSL では Windows 側の PATH にある CLI（pnpm グローバル・docker）を拾うので WSL 側にも入れる」「エージェントフックの登録ファイルは端末ごとの生成物なので、別 OS の端末から持ち込まず `hooks-install` で作る」

## 進め方

- **実行主体**: メインエージェント。ユーザー操作（Docker Desktop、ブランチ切り替えの可否、`hooks.install` の中身）は AskUserQuestion でまとめて確認してから進める。
- **TODO化**: 上の 1〜9 をそれぞれ 1 TODO。README 追記で 1 コミット。

## 実行中に判明した変更

- 4: `just hooks-install`（sync）は導入済みフックの登録を書き換えず `python` のままだった。端末を移ったときは `just hooks-update && just sub-agent-hooks-update` が正しく、README（取得節）と `hook-distribution.md` をこれに揃えた。`infra`・`templates`・`mcps`・`experiments` にも example をコピーして新規に入れた（`hooks.install` は全リポジトリ example のまま。導入済みのセットと同じだった）
- 7: codegraph の Linux 用バンドルは Windows 側ではなく WSL の `~/.codegraph/bundles/` にあり、片付けるものは無かった。WSL 側に入れたのは `codegraph` だけ（ユーザー判断。`playwright-cli`・`pwq`・`pwdo`・`kilo`・`cline`・`copilot` は Windows 側に解決されたまま）。pnpm 11 のグローバル bin は `$PNPM_HOME/bin` で、`~/.bashrc` が `$PNPM_HOME` を PATH に入れていたので直した
- 9: `agent_sessions` の記録先は `$XDG_RUNTIME_DIR/agent-sessions`（`/run/user/1000/agent-sessions`）。ヘッドレスの `claude -p` でセッション id のファイルができることを確認した
