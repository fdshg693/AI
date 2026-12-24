# Step 2: 必須の部品として採用した一覧

`requires_skills` か `requires_hooks` が `none` でないスキル 69 件を、サブエージェント 2 つで調べ、採用と境界の根拠はメインが読んだ。`none` のスキルも、他スキルのファイルを必ず使う手順が無いかを検索した（該当なし）。

## 採用（4 件）

| スキル                      | 項目           | 値                         | 根拠                                                                                                                                                                     |
| --------------------------- | -------------- | -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `task-tracker`              | `needs_hooks`  | `task_tracker_session`     | 再開の手順が読む `sessions.md` は、このフックしか書かない                                                                                                                |
| `ai-chat-apps`              | `needs_skills` | `web-lookup`               | 手順 3 の「公式ページの本文を取る」は、ChatGPT と Gemini では `web-lookup` の `page` で行う。使い方は `page.md` に従い「ここでは繰り返さない」                           |
| `sharing-browser-with-user` | `needs_skills` | `using-playwright-cli`     | ログイン後の Phase 3 が「`using-playwright-cli` の通常手順」だけで、コマンドの仕様も「このスキルでは補わない」                                                           |
| `marp-deck`                 | `needs_skills` | `writing-mermaid-diagrams` | 図を SVG にする手順が「`writing-mermaid-diagrams` の『mermaid-cli で描画・検証する』」だけで、代わりが無い。図の無い資料なら要らないが、構成案は全スライドに図の欄を持つ |

どれも、たどって入るスキルは 1 個で、循環は無い。

## 見送った境界の例

| スキル                                                                              | 相手                                         | 見送った理由                                                                              |
| ----------------------------------------------------------------------------------- | -------------------------------------------- | ----------------------------------------------------------------------------------------- |
| `writing-skill-web`                                                                 | `writing-skill`                              | 前提知識（REQUIRED BACKGROUND）とあるが、手順とスクリプトは自分で持ち、最後まで終えられる |
| `parallel-agent-worktree`                                                           | `linear-cli`                                 | 要るのは CLI で、`requires_repo_tools` にある。スキルは設定エラーのときの案内だけ         |
| `copilot-writing-skills`・`copilot-writing-plugins`・`writing-copilot-instructions` | `github-copilot-docs`・`vscode-copilot-docs` | 最新仕様の確認。公式ページの URL か、手順の本体が自分の側にある                           |
| `cursor-plugin-use`・`cursor-sdk-use`                                               | `cursor-docs`・`cursor-skill-use`            | 最新仕様の確認。取れないときの代わりか、手順の本体が自分の側にある                        |
