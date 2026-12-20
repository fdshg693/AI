---
type: Plan Step
status: implementing-done
---

# Step 2: CLI が更新を促す

## やること

CLI が応答のヘッダーを読み、推奨版より古ければ警告し、426 で断られたら更新方法を出して終わる。版は minor を上げる。契約は[概要](00-overview.md#サーバーと-cli-の契約)。

## 読むべきファイル・実行推奨Grep

**通信とエラー表示の流れを確認するため（優先度: 高）**

- 読む: `tools/agent-mailbox/agent_mailbox/client.py` — 成功と `HTTPError` の両方で応答を読む箇所、再送の条件
- 読む: `tools/agent-mailbox/agent_mailbox/cli.py` — `tool_version`・`connect`・`_refused`・`main`・`AI_HELP_NOTES`
- Grep: `Client\(|connect\(` in `tools/agent-mailbox` — クライアントを作る箇所（`init` も通る）

**テストとインストール方法を確認するため（優先度: 中）**

- 読む: `tools/agent-mailbox/tests/conftest.py` — 模擬サーバーは応答ヘッダーを指定できる
- 読む: `docs/integrations/justfile` — `agent-mailbox-local`（editable）と `agent-mailbox-git`
- 読む: `maintenance/docs/tool-conventions.md` — 版数の SSOT と自動バンプ

## 触るファイル

- 変更: `tools/agent-mailbox/agent_mailbox/client.py` — 応答のヘッダーから推奨版を読み、呼び出し元に渡す
- 変更: `tools/agent-mailbox/agent_mailbox/cli.py` — 版の比較、警告、`cli_outdated` の表示、`AI_HELP_NOTES`
- 変更: `tools/agent-mailbox/tests/test_cli.py`
- 変更: `tools/agent-mailbox/pyproject.toml` — minor を手で上げる
- 変更: `tools/agent-mailbox/README.md` — 「更新」節、終了コードの説明
- 変更: `tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md` — 更新の案内が出たときの行動。`meta.version` も上げる
- 変更: `tools/_plugin/my-tools/skills/CATALOG.md` — pre-commit が書き換える。自動ではステージされないので、同じコミットに入れる
- 変更: `docs/integrations/cli-tools.md` — 「9. agent-mailbox」から更新手順へのリンク
- 変更: `uv.lock` — アンブレラで `uv lock`

テストで確かめること:

- 推奨版より古いと、標準エラーに 1 回だけ警告し、標準出力と終了コードは変わらない。通信が複数回ある `show` でも 1 回
- 同じ版・新しい版・ヘッダー無し・崩れた値では、何も出さない
- `cli_outdated` は終了コード 1 で、送り直さず、更新方法を出す。`claim` でも 1
- `--version`・`--ai-help` は通信せず、警告も出さない

## 決定事項・注意点

- **警告は標準エラーに出す。** 標準出力は結果だけ、という今の約束を保つ。
- **`cli_outdated` の終了コードは 1。** 端末の環境の問題で、入力や依頼の状態の問題ではない。0.2.0 以前は未知のエラーを 2 で返し、これは変えられない。どちらも 0 以外なので、`claim` の失敗として扱われる。
- **更新方法は入れ方で分ける。** `tool_version` と同じく、隣に `pyproject.toml` があれば editable とみなす。
  - editable: `tools` サブモジュールの中で `git fetch origin` と `git merge origin/main` を行う（`branch-and-pr-workflow.md` の「mainの更新を取り込む」と同じ）。再インストールは要らない。`just sub-init` は案内しない。アンブレラが記録した commit までしか進まず、作業ブランチからも外れるため。
  - それ以外: 版を固定しない `uv tool install "git+https://github.com/fdshg693/AI-tools.git#subdirectory=agent-mailbox"` をもう一度実行する（`docs/integrations/justfile` の `agent-mailbox-git` と同じ）。`uv tool upgrade` は案内しない。タグで固定して入れたものが上がらないため。uv 0.13.5 と検証用の git リポジトリで、どちらの挙動も確認済み。
- **AI が勝手に更新しない。** pull は作業ツリーを変えるので、ユーザーに伝えて判断を待つ。警告だけなら今の作業は続けてよく、拒否されたら送受信できていない。スキルと `AI_HELP_NOTES` にこの区別を書く。
- サーバーから来た版は、数字として読めたものだけを表示する。
- 版を手で上げた変更は、コミット前にステージする。ステージしていないとコミットが止まる。その後に `tools/agent-mailbox` を変えるコミットを足すと、patch が自動で上がる。
- 今ある `warn_ignored`（サーバーのほうが古い場合の警告）は残す。向きが逆で、役割が重ならない。

## ルール更新ポイント

- `tools/agent-mailbox/README.md`: 「更新」節に、入れ方ごとの更新手順を書く。サーバーの最低版・推奨版に使う版は、自動バンプの patch ではなく minor を手で上げる、と加える。しきい値を上げる規則の正本は `infra/agent-mailbox/AGENTS.md` とし、リンクにする。

## 進め方

- **実行主体**: メインエージェント。着手前に `just --justfile maintenance/scripts/justfile skill-tool-impact agent-mailbox` で影響範囲を見る。
- **TODO化**: 1 項目（`tools` の 1 コミット）。`uv run pytest tools/agent-mailbox` が通れば完了。`uv.lock` と `docs/` はアンブレラのコミットに入れる。
