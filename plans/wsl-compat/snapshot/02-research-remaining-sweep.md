---
type: Plan Step
status: planning-research
---

# Step 2: 未確認のスキル・ツール・フックを WSL で総ざらいする

> [00-overview.md](00-overview.md) の続き。Step1 完了後に行う（セットアップ由来の失敗を混ぜないため）。

## やること

プラン作成時に確認できたのは、workspace の pytest・pre-commit・links・agent-compat-sync・Claude のフック登録まで。それ以外を WSL で実際に動かし、動かないものを一覧にする。このステップではコードを直さない。見つかった不具合は、性質に応じて 03（テスト）・04（justfile）・05（通知）の本文へ追記するか、新しいステップファイルを足して overview に載せる。

## 調査観点

優先度順。各項目「実行したコマンド／結果／原因の見立て」を残す。

1. **配布する CLI**: `registry/repo-tools.yaml` の `release: true` のツールを、それぞれのインストール手順（`docs/integrations/justfile`、各ツールの README）どおりに WSL へ入れ、`--help` と代表的なサブコマンド 1 つを実行する
2. **エージェントフック（Claude 以外）**: `.codex/hooks.json`（`nested_agents_md`・`scoped_rules`・`agent_sessions`）、`.kilo/plugin/`（TS のフック）が Linux で起動するか。Claude の残りのフック（`long_run_collector`・`stop_alert`・`task_tracker_session`）も、Step1 後の実セッションでエラーログが出ないか
3. **スキルが同梱するスクリプト**: `git ls-files '*/scripts/*'` などでスキル配下のスクリプトを列挙し、OS 依存のもの（`powershell.exe`・`.ps1`・`cmd`・`%APPDATA%`・`\\` パス・`C:/`・`bash.exe`）を Grep で拾う。素の `python` 呼び出しは 07 が扱うのでここでは数えない。既知の候補:
   - `skills/plugins/browser/skills/sharing-browser-with-user/`（`notify-user.ps1` を `powershell.exe -File ${CLAUDE_SKILL_DIR}/...` で呼ぶ。WSL では Linux パスのままなので `wslpath -w` が要るはず。既定が「Windows＋実 Chrome」）
   - `skills/plugins/cc-knowledge/skills/claude-code-openai-gateway/gateway/smoke-test.ps1`（`.sh` 版もある。どちらを案内しているか）
   - 実行権限の無い `.sh`（`infra/ai-logs/scripts/*.sh`、`skills/plugins/coding/skills/systematic-debugging/find-polluter.sh`、`tools/browser/test-sites/serve.sh`）が `bash x.sh` 以外の形で案内されていないか
4. **Windows のパスを直書きしている設定**: `rg -n 'C:/|C:\\\\|bash\.exe|\.exe"' -g '!node_modules' -g '!*.lock*'`。justfile 以外（スクリプト、設定 example、ドキュメント）にあるもの
5. **workflow**: `workflow/claude-docker`（Docker、パスのマウント）、`workflow/wrapper`、`workflow/automation`（`process.py` の Windows Job 分岐の Linux 側）
6. **サイト・MCP**: `just skills-site-check`、`site/tools-site` のビルド、`mcps/dynamic_prompt`・`mcps/memo` の起動（`quiz_stdio.py` の `netstat` 分岐）
7. **その他 just レシピ**: 各 justfile の `default` 一覧から、課金・外部変更が無いレシピを実行（`maintenance/scripts/justfile` の生成系、`agent-compat/hooks/agent-tooling/justfile` の `generate`・`test`）
8. **WSL 固有の落とし穴**: `/mnt/c` 上のリポジトリではなく ext4 上（`/home`）にある前提で、Windows 側の同じリポジトリと設定ファイルを共有していないか（`~/.config/<tool>/` と `%USERPROFILE%\.config\` の分離。`maintenance/docs/tool-conventions.md` 59 行目）

## 調査結果

（実行時に記入。要約と、どのステップへ反映したかだけを書く。コマンド出力の詳細は `progress/02-sweep-results.md` に置く）

## 進め方

- **実行主体**: 観点 1・3・6 の「実行して結果を表にする」作業は、観点ごとにサブエージェント（general-purpose）へ委任してよい。課金が発生するもの・外部へ書き込むもの（Azure/AWS へのデプロイ、LLM API 呼び出し）は実行させない。結果の振り分け（どのステップに足すか、直すか直さないか）はメインが判断する。
- **TODO化**: 観点 1〜8 をそれぞれ 1 TODO。最後に「03〜05 と overview への反映」を 1 TODO。
