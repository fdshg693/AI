---
type: Plan Step
status: implementing-done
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

詳細な表は [progress/02-research-results.md](progress/02-research-results.md)。

- 取得スクリプトは 15 本（`ai-chat-apps` は `download_index.py all` の 1 本が取得役。`download_url_index.py` は部品、`fetch_claude_pages.py` は都度取得で対象外）。`--force` はどれも「鮮度チェックを飛ばして取り直す」で同じ意味。
- 毎回変わる行は全出力とも `fetched_at:`（既定の volatile で落ちる）。加えて `ai-chat-apps` は `generated_at:`、CLI ヘルプ系 6 本は `version:` がある。
- 前提: docs 系 6 本と `ai-chat-apps` はネットワークだけ。CLI 系 6 本はその CLI が要る（この Mac では `codex`・`copilot` のみ入っている）。
- 出力の大きさは最大で `kilo-code-docs/output/llms.txt` の 1.4MB。既存の `claude-code`（llms-full.txt 約 10MB）より小さく、出力ファイルごとの diff をサブエージェントに渡す今の形で足りる。
- 今の設定項目で表せないものが 2 つある。
  - `copilot-cli-docs` は `output/topics/*.txt`・`output/commands/*.txt`（計 70 余り、毎回作り直し）を書く。出力を固定パスで列挙する今の形では、増えた・消えたファイルを拾えない。
  - `codex-docs`・`antigravity-docs` は `output/` を gitignore している。state も output も無い状態で初回を走らせると、全文が「追加」として diff に出る。
- `vscode-copilot-docs` は LLM による選別（`aim` CLI）で excerpt を作るもので、上流の取得ではない。仕組みに乗せない。
- `agy-cli-docs` のコミット済み出力は Windows で作られており（`agy.exe`）、Mac で取り直すと表記だけの差分が出る見込み。

### 対象 ID のまとめ方（メインの判断）

ツールごとにまとめず、docs と CLI を別 ID にする（`claude-code` / `claude-cli` と同じ分け方）。生成が 1 本でも失敗するとその対象の state を更新しないので、CLI 未導入でまとめると docs 側の基準まで止まるため。ID は `antigravity-docs`・`agy-cli`・`cline-docs`・`cline-cli`・`codex-docs`・`codex-cli`・`copilot-cli`・`cursor-docs`・`cursor-cli`・`github-copilot-docs`・`kilo-docs`・`kilo-cli`・`ai-chat-apps` の 13 件。

## 進め方

- **実行主体**: スクリプトを読んで表にするだけなので、読み取り専用のサブエージェント（Explore）に委任してよい。ID のまとめ方と、乗せない対象の判断はメインが行う。
- **TODO化**: ステップ全体で 1 項目。表を本ステップに書き、Step3 の「触るファイル」「決定事項」を更新してから完了にする。
