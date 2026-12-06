---
type: Plan Step
status: ready
---

# Step 2: ai-tools-knowledge の取得スクリプトを調べる

> [01-generalize-and-rename.md](01-generalize-and-rename.md) の続き。このステップではコードを書かない。結果は [03-add-ai-tools-targets.md](03-add-ai-tools-targets.md) のプラン本文へ直接反映する。

## やること

`skills/plugins/ai-tools-knowledge/skills/` にある取得スクリプトごとに、`targets.toml` の 1 ブロックを書くのに必要な事実を集める。

## 調査観点

スクリプトごとに次を確認する。「取得スクリプトがある」は、スキル直下または `scripts/` の下に `download_*`・`generate_*`・`fetch_*` の `.py` があることとする（対象: `agy-cli-docs`・`antigravity-docs`・`cline-cli-docs`・`cline-docs`（`scripts/download_cline_reference.py`）・`codex-cli-docs`・`codex-docs`・`copilot-cli-docs`・`cursor-cli-docs`・`cursor-docs`・`github-copilot-docs`・`kilo-cli-guide`・`kilo-code-docs`・`vscode-copilot-docs`・`ai-chat-apps`）。

- 出力ファイルのパス（1 スクリプトで複数書くか）
- `--force` の有無と意味（全スクリプトに文字列はある。挙動が同じかを確認）
- 出力に入る時刻・取得元など、内容と関係なく毎回変わる行のキー名
- 前提（その CLI が入っていないと失敗する、API キーが要る、ネットワークのみ、など）
- 出力の大きさ（diff を丸ごとサブエージェントに読ませて問題ないか）
- 対象 ID のまとめ方（例: `codex` に `codex-docs` と `codex-cli-docs` をまとめるか、別 ID にするか）
- `ai-chat-apps`（索引 + ページ取得の複数スクリプト）と `vscode-copilot-docs`（抜粋生成）が、この仕組みに乗る形かどうか

## 調査結果

（実行時に要約を書く）

## 進め方

- **実行主体**: スクリプトを読んで表にするだけなので、読み取り専用のサブエージェント（Explore）に委任してよい。ID のまとめ方と、乗せない対象の判断はメインが行う。
- **TODO化**: ステップ全体で 1 項目。表を本ステップに書き、Step3 の「触るファイル」「決定事項」を更新してから完了にする。
