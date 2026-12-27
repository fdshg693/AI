---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

> [00-overview.md](00-overview.md) の最後のステップ。手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [x] `README_EN.md` と `CONTRIBUTING.md` のサブモジュール一覧に `experiments` が無い（プラン作成時） → このプランで対応（Step 2）
- [ ] `ai-chat-apps` の機能マップの最終確認日が 2026-11-18 で、30 日を過ぎている。ChatGPT の GPTs（2026-12-11）と Gemini の Gems（2026-12-17）の廃止予定日も過ぎた（プラン作成時）
- [ ] `ai-chat-apps` は Codex・Copilot・Cursor 向けの `ai-tools-knowledge` から外れ、これらのツールには届かなくなった。要望が出たら `chat-apps-knowledge` にマニフェストを足す（Step 3）
- [ ] `skill-tools` で `ai-chat-apps`・`french` を入れたプロジェクトは自動で追従しない。`ai-chat-apps` は `skill-tools skills remove <旧 ID>` のあと、新しい ID（`chat-skills/_plugin/chat-apps-knowledge/skills/ai-chat-apps/SKILL.md`）で入れ直す。`french` は届け方が決まるまで `skill-tools` からは入れられない（Step 3）
- [ ] `upstream-docs-sync` の `ai-chat-apps` の前回値（gitignore 済みの `state/`）は、ファイル名がパス由来なので、ほかの端末では次回が初回扱いになる。この端末の分は改名済み（Step 3）
- [ ] `.github/workflows/skill-site.yml` の `paths` に `agent-compat` が無い。そのポインタだけの更新では公開サイトが作り直されない（以前から。Step 3 で気づいた）
- [ ] `just skills-site-check` の通しの確認は未実施（この端末に `OPENROUTER_API_KEY` が無い）。push 後に CI の Skill site で確かめる（Step 3）
- [ ] push するときは、`chat-skills` と `skills` をアンブレラより先にする（Step 3）

## 完了記録
