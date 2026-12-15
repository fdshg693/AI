# Step 4 の実行メモと完了記録

## 計画との差分

- 計画の一覧に無かった `maintenance/docs/skill-tool-relations.md` と `committing/SKILL.md` も直した。どちらも登録済み CLI を `tools/` 配下だけと書いていた。
- `textgraph` の索引が無かったので `textgraph init` で作った（`.textgraph/` は gitignore 済み）。

## 完了記録

- 完了範囲: Step 1〜4 のすべて。
- 検証: `maintenance/scripts/tests` と `workflow/agentflow` のテストが通った。一時フォルダへの `agentflow-local` のインストールと、アンブレラの外での `agentflow --version`・`agentflow list` が動いた。`textgraph check` で、変更した文書にリンク切れが無いことを確かめた。
- 未実施: 実 API を呼ぶ `minimal_agent` の実行、Windows でのインストール、skills-site のビルド（CI に任せる）。
- 残り: push と main へのマージ。`AI-workflow` の main に入るまで、マーケットプレイス経由では `workflow-tools` を入れられない。
