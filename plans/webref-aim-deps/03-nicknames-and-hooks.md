---
type: Plan Step
status: ready
---

# Step 3: 略記を基本線と呼ばない

> [00-overview.md](00-overview.md) の続き。01 の「`--model` を省略時に渡さない」と同時に進めてよい。02 のスキル本文とは独立。

## やること

文書と Claude フックが、特定の aim 略記をどの PC でも使える基本線として書いている箇所をやめる。使える略記は各 PC の `models.json` と `aim --list-models` だけにする。

## 読むべきファイル

**文書が名指ししている略記を確認するため（優先度: 高）**

- 読む: `maintenance/docs/tool-companion-skills.md` のモデル選択の文 — `minimax-m3` / `gpt-oss-120b` / `glm-5.2` / `gpt-5.6-luna`
- 読む: `maintenance/docs/aim-automation.md` の「モデル階層」 — `mini-m3` / `gpt-120b` / `glm-5.2` / `gpt-luna`。FB の H には無いが同じ名指し
- 読む: `tools/llm/aim/docs/library.md` と `tools/llm/aim/README.md` — サンプルコードと例示の略記
- 読む: `tools/llm/aim/models.json.example` — コミットされている例は `glm-5.3-flash` と `gemini-3.8-flash` だけ。文書の略記と一致しない
- 読む: `tools/_plugin/my-tools/skills/aim-cli/SKILL.md` — 略記を基本線として書いてあれば直す。書いてなければ触らない

**フックの正本を確認するため（優先度: 高）**

- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/common/aim_client.py` の `run_aim` — 常に `["aim", "--model", model]` を組む。3 つの要約・翻訳フックはここへ文字列を渡すだけ
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/summarize_read.py`、`summarize_webfetch.py`、`translate_prompt.py`、`recommend_skills.py` — 既定略記と、環境変数で上書きする箇所。`recommend_skills` は `MODELS[model]` で実 ID を引く
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md` の「生成物は手編集しない」 — `hooks/generated/claude/` は generate の出力
- Grep: `adapters/claude` の `DEFAULT_MODEL` — 上の 4 ファイル以外に同じ既定が無いか

## 触るファイル

### 変更

- `maintenance/docs/tool-companion-skills.md` — 基本線の略記リストを、「`models.json` の `default` と `aim --list-models`。特定略記をリポジトリの基本線にしない」に変える
- `maintenance/docs/aim-automation.md` — 同じ
- `tools/llm/aim/docs/library.md` — 関数引数の既定略記と、エスカレーション先としての名指しをやめる。略記の一覧は複製しない（ファイル自身がそう書いている方針を、例示にも適用する）
- `tools/llm/aim/README.md` — 例の JSON が `models.json.example` と違う略記を「通常の形」として見せている箇所を、example に合わせるか、example への参照に変える
- `tools/llm/aim/aim_cli.py` — `--help` の epilog にある `--model glm-5.2` を、略記を名指ししない例に変える。help 文を固定しているテストがあれば期待を更新する
- `tools/_plugin/my-tools/skills/aim-cli/SKILL.md` — 読む結果、名指しがあれば同じ方針。`meta.version` を上げる
- `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/common/aim_client.py` — `run_aim` はモデルが空なら `--model` を付けない。このモジュールに `DEFAULT_MODEL` は置かない（生成時のインライン化で各フックの同名定数と衝突する）
- `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/summarize_read.py`
- `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/summarize_webfetch.py`
- `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/translate_prompt.py`
- `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/recommend_skills.py`
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/claude/` の対応する生成物 — 手編集せず `generate` の結果として更新する。その後、アンブレラで `just hooks-update` と `just sub-agent-hooks-update`（配置先は gitignore。実行中の Claude が読むのは generated ではなく配置先）
- これらのフックの既存テストで既定略記を固定しているもの — subprocess の 3 フックは「環境変数が無いときは `--model` を渡さない」、`recommend_skills` は「`models.json` の default」に期待を更新する

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                           | 理由                                                                                                                                                                       |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `summarize_read` / `summarize_webfetch` / `translate_prompt` は、環境変数が設定されているときだけその略記を `run_aim` に渡す。未設定なら空を渡し、`aim_client.run_aim` が `--model` を付けない | 3 フックは自分で引数リストを組まず `run_aim` に渡している。アダプタだけ変えてもフラグは残る。`DEFAULT_MODEL` を `aim_client.py` に複製すると、インライン化で名前が衝突する |
| `recommend_skills` は未設定時に `aim_cli` が `models.json` から読んだ default 略記を使う。`MODELS[model]` で実 ID を引く形は残す。無効な環境変数のフォールバックも固定の `mini-m3` にしない    | このフックは `--model` を省略できない。キーが無いと `MODELS[model]` が引けない                                                                                             |
| `hooks/generated/` は編集しない。アダプタを変えたあと generate し、generate-check に合わせ、続けて `just hooks-update` と `just sub-agent-hooks-update` で配置する                             | 生成物を手で直すと次回 generate で戻る。Claude が実行するのは gitignore された配置先で、generate だけでは Read 要約の略記が変わらない                                      |
| `models.json.example` の中身（どのモデルを example に置くか）は変えない                                                                                                                        | example は「ファイルの形」の見本。全 PC の基本線ではない                                                                                                                   |
| フックの失敗時に処理を止めない既存の挙動は変えない                                                                                                                                             | これらのフックは要約できなくても Read 等を失敗させない、と先頭に書いてある                                                                                                 |
| このステップは FB の H に、スコープ確認で見つかったフックと `aim-automation.md` を加えたもの                                                                                                   | D の grep 対象にはフックが無かった。同じ直書きを残すとスキルだけ直しても Read 要約で再発する                                                                               |

## ルール更新ポイント

- `maintenance/docs/tool-companion-skills.md` と `maintenance/docs/aim-automation.md`: モデル選択の段落を「略記の正本は PC ごとの `models.json`」に書き換える。新しい文書は作らない
- `tools/llm/aim` の README と `docs/library.md`: 同じ方針。aim の使い方スキルが名指しをやめる場合は、その SKILL.md がルール側の説明になる
- フック側に新しい規約ファイルは足さない。アダプタ先頭の環境変数の説明（既定略記の文言）を、未設定なら aim の default に任せる、に変える

## 進め方

- **実行主体**: 文書はメイン。フックはアダプタを読み、generate と既存テストまでメインが行う。
- **TODO化**: 「maintenance と aim の文書（`aim_cli.py` の epilog を含む）」「`aim_client.py` と 4 アダプタ、generate、テスト、`just hooks-update` と `just sub-agent-hooks-update`」の 2 項目。文書はアンブレラ（`maintenance/`）と `tools/` サブモジュールに分かれる。フックは `agent-compat/` サブモジュール。配置コマンドはアンブレラ。
