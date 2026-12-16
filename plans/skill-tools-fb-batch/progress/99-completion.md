# 完了記録

## 完了範囲

- Step1〜6 すべて完了。FB 7 件（`tools/skill-tools/fb/tools/agentflow/` の 6 件と `fb/skills/alpha/` の 1 件）に対応し、ファイルを削除した。
- Step6: 同伴スキル `agentflow-cli` を 1.2.0 に上げ、起動ワークフローのテーブルだけ必須・起動時の extra 検査・`--fix-final-verify`・copilot_cli の制約（検索ツールなし、Claude 系は新しいフォルダを作れない）を反映。アンブレラで `workflow` のポインタを更新。

## 検証

- `uv run pytest workflow/agentflow`: 520 passed, 4 skipped（2026-12-16）。
- FB の削除は `find tools/skill-tools/fb -type f` で 0 件を確認。

## 計画との差分

- Step6: `fb/` 配下にもともと空だった `fb/tools/agent-logs`・`fb/skills/agentflow-cli`・`fb/skills/claude-logs-investigate` は、このプランの対象外（他の FB の置き場）なので残した。削除したのは中身を消した `fb/tools/agentflow`・`fb/skills/alpha` だけ。
- それ以外は差分なし。
