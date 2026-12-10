# Step 2 実装メモ

## 検証

- 変更した Python は `python -m py_compile` で構文を確認した
- `ai-sdk-docs` / `linear-docs` / `vercel-docs` / `apify-docs` の `fetch_doc_page.py` は、新鮮な全文キャッシュに対して次を確認した（ネットワークも aim も呼ばない）
  - `--summarize` 無しでは `already fresh` で終わり、要約関数は呼ばれない
  - `--summarize` で要約ファイルが無いときは全文を再取得せず、`--model` 無しで要約関数が 1 回だけ呼ばれる
  - 要約ファイルができたあとの再実行は `already fresh` で、要約関数は増えない
- `extract_doc_section.py`（`ccusage-docs` / `kilo-code-docs`）には `fetched_at` の早期 return が無いので、再試行分岐は足していない
- 下流の `skill-tool-impact` は `kilo-code-docs` / `vscode-copilot-docs` / `litellm-docs` に must-see があった。いずれも製品知識の参照で、起動コマンドや略記の直書きは無かった

## 計画との差分

差分の要約は [02-copied-skills.md](../02-copied-skills.md) の「実行中に判明した変更」。`ai-chat-apps` は契約を満たすので未変更。

## 完了記録

- 完了範囲: Step 2。要約経路 7 スキルへ opt-in・略記の非直書き・失敗分類・PEP 723・meta・開示。`fetched_at` で要約前に return する 4 つの `fetch_doc_page.py` は、要約ファイルが無いとき要約だけやり直す。起動だけの 5 スキルは `uv run <script>.py` と注入の失敗耐性。標準ライブラリだけの 2 スキルに PEP 723 は足していない
- 検証結果: 上記
- 計画との差分: あり（help YAML 注入の失敗耐性、`pyyaml` の meta、replit README の起動例）。挙動の契約は計画どおり
