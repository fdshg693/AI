# Step 4 実行メモ（tools）

## コミット

tools サブモジュール:

- 3555536 feat(my-agents): default to gpt-6.1-terra instead of retired gpt-5.6-luna
- 2bd07ad feat(pwq,pwdo): switch the example models to ds-flash and kimi
- fc2fe25 feat(aim2): align the example models with registry/models.yaml
- 4a686e3 feat(aim): make ds-flash the default and kimi the escalation target

skills サブモジュール（aim の略記に合わせて前倒し）:

- 9a22da9 fix(vscode-copilot-docs): use the current aim aliases for --model

アンブレラ（ポインタ更新と同じコミット）: `registry/models.yaml` の allow 追加、`maintenance/docs/aim-automation.md`・`tool-companion-skills.md` の aim 略記。

## 計画との差分・実装中の判断

- **pwdo の example と README の食い違い**: README・AGENTS.md は実測（2026-09）に基づき `ds-flash` を既定と書いていたが、example の既定は `flash-lite` のままだった。example を `ds-flash`／`kimi` にしたことで両者が揃った。ただし実測時の `ds-flash` は `deepseek/deepseek-v4-flash-0731` で、今は `deepseek/deepseek-v4.1-flash-1214`。README の比較表は実測の記録として残し、表の下に「新しい ID での実測は未取得」と注記した。AGENTS.md「既定値を動かすとき」に従う取り直しは Step7 に足した。
- **`docs/topics/browser-automation/site-recon.md:25`**: 2026-09-15 の測定条件の表なので値を残し、`registry/models.yaml` の `allow`（`ids: [google/gemini-2.5-flash-lite]`）に入れた。
- **aim-cli の SKILL.md**: 既にモデル表・エスカレーション表を持たず `aim --ai-help` を正本にしているので変更なし。
- **aim の README の `:free` の例**: `openai/gpt-oss-120b:free` を `<author>/<slug>:free` にした（`--web` の検証記録の `mini-m3` は「当時の既定モデル」と書き換えた）。
- **aim2 の typecheck**: `src/providers/openrouter.ts(13,5)` の TS2322 が 1 件出るが、変更前から同じ 1 件（今回の変更とは無関係）。テストは 122 件すべて通過。
- **tools-site の `docs/tools/aim.md`**: README からの生成物で gitignore 済み。手を入れない。
- **残っている古い aim 略記**（担当ステップどおり）: agent-compat の `recommend_skills.py` の `DEFAULT_MODEL = "mini-m3"`（Step6）、`extract_doc_section.py` 3 本の docstring（Step5）。`maintenance/docs/*.md` の frontmatter `generated: { by: reference_agent/cline-glm-5.2 }` は生成元の記録で、対象外。

## 検証

- my-agents: `my-agents new-agent --help` の `--model` の既定が `gpt-6.1-terra`（テストは無い）
- pwq/pwdo: example を `loadModels`／`resolveModel` で読み、既定 `ds-flash` と `kimi` が解決できること。`tsc --noEmit` は通過。`OPENROUTER_API_KEY` が無いため実呼び出しは**未確認**（Step7）
- aim2: `pnpm test` 122 件通過
- aim: `pytest tools/llm/aim/tests` 95 件通過
- vscode-copilot-docs: 2 スクリプトの `--help` で `--model {ds-flash,kimi}`
- `just models-check --warn-only`: `tools/`・`docs/topics/browser-automation/`・`aim-automation.md`・`tool-companion-skills.md` の指摘は 0 件
