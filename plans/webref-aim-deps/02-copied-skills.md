---
type: Plan Step
status: implementing-done
---

# Step 2: 既存コピーへ契約を広げる

> [01-template.md](01-template.md) の契約が決まってから着手する。雛形ファイルでコピーを上書きしない。

## やること

雛形と同じ要約経路を持つスキルに、Step1 の挙動・meta・開示を入れる。aim を呼ばない webref コピーには、起動と Python 依存だけを入れる。

## 読むべきファイル

**契約の正本（優先度: 高）**

- 読む: [01-template.md](01-template.md) の決定事項 — コピーが合わせる契約
- 読む: Step1 実施後の `extract_doc_section.py` と `generate_llms_excerpt.py` と `webref_cli.py` — 失敗分類と PEP 723 の実物。差分の機械適用はしない

**aim を呼ぶコピーで、サイト固有の部分を残すため（優先度: 高）**

- 読む: 各スキルの `webref_cli.py` の `SUBCOMMANDS` と、`fetch_doc_page.py` / `extract_doc_section.py` の URL・出力先・閾値 — 触ってよいのは要約・モデル・鮮度・失敗メッセージ・依存宣言
- 読む: 各 `SKILL.md` の meta と起動行 — すでに `uv run <script>.py` のもの（`linear-docs`、`vercel-docs`）は起動の形を壊さず、PEP 723 と注入の失敗耐性と meta を足す
- Grep: 対象スキルディレクトリの `DEFAULT_SUMMARIZE_MODEL` / `DEFAULT_MODEL` / `choices=` — 直書きと固定 choices の残件

**aim を呼ばないコピーで、余計な aim 宣言を足さないため（優先度: 中）**

- 読む: `langchain-docs`、`deepseek-harness-docs`、`litellm-docs`、`replit-docs`、`claude-agent-sdk` の SKILL.md の起動行と `webref_cli.py` の先頭
- 読む: `ai-chat-apps/webref_cli.py` の PEP 723 と SKILL.md — 注入が無く、契約を満たすなら変更しない
- Grep: これらのディレクトリの `aim` — ヒットしたら要約グループへ移す。無ければ `requires_repo_tools` に aim を足さない

## 触るファイル

### 変更（要約経路あり。挙動、入口の PEP 723、SKILL.md の起動・meta・開示）

- `skills/plugins/topics/skills/ai-sdk-docs/` — `fetch_doc_page.py`（`minimax-m3`。`fetched_at` で要約前に return する）、`webref_cli.py`、SKILL.md。FB の再現元。`requires_repo_tools: aim` は既にある
- `skills/plugins/topics/skills/ccusage-docs/` — `extract_doc_section.py`（鮮度の早期 return は無い）、`webref_cli.py`、SKILL.md、`README.md`、`official-docs.md`。download の注入は素の `python`。隣の `generate_ccusage_help_yaml.py` は aim 経路ではないので、aim 用の変更を入れない
- `skills/plugins/topics/skills/linear-docs/` — `fetch_doc_page.py`（`glm-5.3-flash`。`fetched_at` で早期 return）、`webref_cli.py`、SKILL.md。起動は既に `uv run <script>.py`
- `skills/plugins/topics/skills/vercel-docs/` — `fetch_doc_page.py`（`glm-5.3-flash`。`fetched_at` で早期 return）、`webref_cli.py`、SKILL.md。起動は既に `uv run`
- `skills/plugins/topics/skills/apify-docs/` — `fetch_doc_page.py`（`fetched_at` で早期 return）と `generate_apify_excerpt.py`（どちらも `gemini-3.8-flash`）、`webref_cli.py`、SKILL.md、`README.md`
- `skills/plugins/ai-tools-knowledge/skills/kilo-code-docs/` — `extract_doc_section.py`（鮮度の早期 return は無い）、`webref_cli.py`、SKILL.md。`allowed-tools` は `python` だけなので `uv run` を足す
- `skills/plugins/ai-tools-knowledge/skills/vscode-copilot-docs/` — `generate_copilot_excerpt.py` と `verify_agent_relevance.py`（choices に `mini-m3` 他）、SKILL.md、README。ページ要約の opt-in とは別で、これらのコマンドはモデル呼び出しが目的。略記の既定と choices を外し、外部送信とキーを開示する

### 変更（aim を呼ばない。起動と PEP 723、注入の失敗耐性だけ）

- `skills/plugins/topics/skills/langchain-docs/` — 素の `python` 注入
- `skills/plugins/topics/skills/deepseek-harness-docs/` — `uv run --with ... python` を、スクリプト内 PEP 723 と `uv run <script>.py` に揃える
- `skills/plugins/topics/skills/litellm-docs/` — `uv run <script>.py` 済み。PEP 723 と注入の失敗耐性
- `skills/plugins/topics/skills/replit-docs/` — `webref_cli.py` は標準ライブラリのみ（`requests` / `typer` は無い）。PEP 723 は足さない。注入が失敗しても本文を落とさないことだけ入れる
- `skills/plugins/cc-knowledge/skills/claude-agent-sdk/` — `scripts/webref_cli.py` は urllib と argparse のみ。PEP 723 は足さない。注入の失敗耐性だけ。起動例は SKILL.md に加え `reference-map.md`、`node.md`、`python.md`
- `skills/plugins/ai-tools-knowledge/skills/ai-chat-apps/` — 確認のみ。契約を満たしていれば差分を作らない

各 SKILL.md は frontmatter を変えたら `meta.version` を上げる。

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                | 理由                                                                                                                                    |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| サイトごとの URL、出力ファイル名、サブコマンド表、閾値の数値は変えない                                                                                                              | 契約の直しと、各ドキュメントサイトへの適応は別                                                                                          |
| 要約グループの meta は概要の宣言（aim、`OPENROUTER_API_KEY`、`uv` と aim の導入、`aim-cli`）に揃える。既に書いてある値は消さないで不足を足す                                        | `ai-sdk-docs` は `requires_repo_tools` だけ直っており、env と install と skills が `none`                                               |
| 導入コマンドのパスは配布先には無い、と本文に書く。aim が無くても全文取得は成功する、と書く                                                                                          | FB の現場はこのリポジトリではない                                                                                                       |
| 起動グループには aim の meta を足さない。`requests` / `typer` を import するスキルだけ `dependencies` に足す                                                                        | 宣言は実際に使うものだけ。langchain-docs は `dependencies: none` のまま typer を import している。標準ライブラリだけの 2 スキルは次の行 |
| `vscode-copilot-docs` の 2 スクリプトは「既定で要約しない」ではなく「既定の略記と choices を消す」                                                                                  | スクリプトの目的が判定と抜粋生成であり、ページ fetch の閾値要約ではない                                                                 |
| 要約欠落の再試行を入れるのは、`fetched_at` で要約前に return する 4 つの `fetch_doc_page.py` だけ。`ccusage-docs` と `kilo-code-docs` の extract にはこの return が無いので足さない | FB の F は `ai-sdk-docs` の fetch-page で起きた。雛形の extract は失敗しても次回また要約を試みる                                        |
| 標準ライブラリだけの `webref_cli.py`（`replit-docs`、`claude-agent-sdk`）に `requests` / `typer` の PEP 723 は足さない                                                              | 素の `python` でも `ModuleNotFoundError` にならない。依存宣言を足すと使っていないパッケージを要求する                                   |
| SKILL.md を変えたプラグインの `CATALOG.md` は lefthook の再生成結果を同じ変更に含める。手で文章を足さない                                                                           | [skill-md-commits](../../maintenance/docs/skill-md-commits.md)。ステージしないと検査が止まる                                            |
| コピー先に雛形の pytest を新設しない。挙動のテストは Step1 が持つ。4 つの fetch の再試行は、各ファイルの分岐を読んで既存テストが無ければ、aim を呼ばない経路の確認に留める          | 複製ごとにテストを増やすと、次のコピーでまたずれる                                                                                      |
| スキル本文のコマンド例も `uv run <script>.py` に揃える。`allowed-tools` の素の `python` は残してよい                                                                                | 正規手順と許可の不一致が FB の一部。手動の回避まで禁止しない                                                                            |

## ルール更新ポイント

- 各スキルの SKILL.md 本文: 要約を有効にする手順、有効時に本文が OpenRouter へ送られ料金が発生すること、キーが要ること、aim が無くても全文で答えられること。起動グループは外部送信の節を足さない
- 新規ルールファイルは作らない。雛形側の契約文は Step1 で更新済みである前提

## 進め方

- **実行主体**: メイン。スキルごとに差分を見てから編集する。サブエージェントに機械置換を任せない（サブコマンド表と URL を壊しやすい）。
- **TODO化**: 「要約経路の 7 スキル」「起動だけの 5 スキルと ai-chat-apps の確認」の 2 項目。どちらも `skills/` サブモジュールの変更。

## 実行中に判明した変更

- `ai-chat-apps` は PEP 723 と `uv run webref_cli.py` があり、起動注入も aim も無いので差分なし
- `ccusage-docs` の help YAML 注入にも `|| echo` を付けた。download 以外の注入失敗でも本文が落ちないようにするため
- `vscode-copilot-docs` の `dependencies: none` は、スクリプトが宣言している `pyyaml` を足して埋めた
- `replit-docs/README.md` の `uv run python` 例も `uv run webref_cli.py` に揃えた
