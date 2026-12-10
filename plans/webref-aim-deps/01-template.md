---
type: Plan Step
status: implementing-done
---

# Step 1: 雛形の要約・起動・依存

> [00-overview.md](00-overview.md) の続き。ここが以後のコピーの正本。

## やること

`writing-skill-web` の同梱スクリプトと、それをコピーする人向けの本文を、概要の契約に合わせる。ページ取得は aim 無しで成功し、要約・抜粋生成は明示したときだけ外部へ送り、モデル略記は直書きしない。

## 読むべきファイル

**いまの要約と失敗の流れを確認するため（優先度: 高）**

- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/extract_doc_section.py` — 閾値超えで aim を呼ぶ箇所、鮮度判定、失敗時の全文フォールバック
- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/generate_llms_excerpt.py` — 抜粋生成は最初から aim を呼ぶ。モデル既定の直書き
- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/tests/test_extract_doc_section.py` と `tests/test_generate_llms_excerpt.py` — 要約の有無と aim 呼び出しを何で固定しているか
- Grep: `writing-skill-web/scripts` の `summarize_via_aim` / `call_aim` / `--model` — 他スクリプト（`fetch_selected_pages.py` など）が aim を呼んでいないことの確認

**起動と依存の先例を確認するため（優先度: 高）**

- 読む: `skills/plugins/ai-tools-knowledge/skills/ai-chat-apps/webref_cli.py` の先頭 — このリポジトリで既にある PEP 723 の書き方
- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/pyproject.toml` 冒頭のコメント — コピー先に pyproject を置かない理由
- 読む: `skills/plugins/web-lookup/skills/web-lookup/SKILL.md` の起動 — `uv run --project` はパッケージ同梱の別パターン。今回はこちらに寄せない
- 読む: `skills/plugins/coding/skills/review/SKILL.md` の依存コメント — `uv run <script>.py` と、`uv run python` を正規手順にしないこと

**コピーする人に何を書かせているかを確認するため（優先度: 中）**

- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/SKILL.md` — 起動注入の例、meta、チェックリスト
- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/web-patterns-reference.md` の要約・抜粋・モデルの節
- 読む: `registry/meta_field.yaml` の `requires_env` / `requires_install` / `requires_repo_tools` / `requires_skills` — 宣言の意味。任意かどうかは本文に書く

## 触るファイル

### 変更

- `skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/extract_doc_section.py` — 要約は opt-in。モデルは指定時だけ渡す。失敗メッセージを分ける。このファイルには `fetched_at` が無いので、鮮度の再試行は足さない
- `skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/generate_llms_excerpt.py` — 既定の略記を消す。失敗メッセージは extract と同じ区別。このコマンド自体はモデル呼び出しが目的なので opt-in にはしない
- `skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/webref_cli.py` — 入口に PEP 723。usage 例の略記直書きと `python` 起動を `uv run` に変える。直接実行される他スクリプトにも、そのファイル単体で `uv run` できる依存宣言を付ける
- `skills/plugins/cc-knowledge/skills/writing-skill-web/tests/test_extract_doc_section.py` — 既定では要約しない、`--summarize` で aim を呼ぶ、モデル省略時は `--model` を渡さない、の期待に更新。鮮度の再試行はこのテストに足さない
- `skills/plugins/cc-knowledge/skills/writing-skill-web/tests/test_generate_llms_excerpt.py` — モデル省略時の期待を更新
- `skills/plugins/cc-knowledge/skills/writing-skill-web/SKILL.md` — 起動例、meta（`requires_env` / `requires_install`。`requires_repo_tools` と `requires_skills` は aim を既に含む）、外部送信の開示、download 失敗でも本文を読むこと。`meta.version` を上げる
- `skills/plugins/cc-knowledge/skills/writing-skill-web/web-patterns-reference.md` — コピー後の調整点から「既定モデル名」を外し、opt-in・PEP 723・meta・開示を書く。全文を `fetched_at` でスキップするコピーは、要約を有効にして要約ファイルが無いとき fresh 扱いにしない、と書く
- `skills/plugins/cc-knowledge/skills/writing-skill-web/README.md` — aim を「常に呼ぶ」ように読める一文があれば、抜粋生成のときだけと分かるようにする

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                         | 理由                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `extract_doc_section` の既定は全文のみ。`--summarize` で aim を呼ぶ。`--no-summarize` は残し、既定と同じ意味にする                                                                                                                                           | 閾値超えの自動要約が、外部送信と課金の黙った経路になっている                                                                               |
| `--model` を省略した呼び出しは引数リストに `--model` を入れない。指定された文字列だけを渡す。choices で略記を固定しない                                                                                                                                      | 受け取れる略記は実行環境の `models.json` だけが知っている                                                                                  |
| 雛形の `extract_doc_section.py` に鮮度キャッシュは足さない。`fetched_at` で早期 return する形をコピーが持つ場合の契約だけ、`web-patterns-reference.md` に書く                                                                                                | その早期 return は `fetch_doc_page.py` の 4 コピーにあり、雛形の extract には無い。ここにキャッシュを新設すると Step2 が別構造へ雛形を写す |
| 警告では aim の usage 全文を埋めない。aim 不在、`--model` の invalid choice、API キー未設定を分け、次の一手（導入は aim の README、`aim --list-models`、`OPENROUTER_API_KEY`）を 1 行出す。呼び出す予告は警告より前に見えるようにする                        | FB では usage に理由が埋もれ、stdout と stderr の順で予告が警告の後に出た                                                                  |
| `generate_llms_excerpt` は opt-in にしない。略記の既定削除、失敗の区別、本文での「索引を外部モデルに送る」開示だけ行う                                                                                                                                       | このスクリプトの仕事が抜粋の生成であり、呼ぶ側が実行を選んでいる                                                                           |
| 依存は入口の PEP 723。`pyproject.toml` はテスト用のままコピー手順に含めない。雛形ディレクトリは uv workspace メンバーなので、ここでの `uv run <script>.py` がプロジェクト環境に乗っても、コピー先（メンバーではない）では PEP 723 で解決できることを優先する | ファイル先頭のコメントが、コピー先にこの pyproject を置かない理由を書いている。配布先にはワークスペースが無い                              |
| 正規の起動は `uv run <script>.py`。注入行は download の非 0 でもスキル本文が残る形にする                                                                                                                                                                     | 配布先にはこのリポジトリのワークスペースが無く、素の `python` は `typer` 不足でスクリプトの前に死ぬ。uv が無いときも本文は要る             |
| ワークスペースの `uv run pytest` が PEP 723 付きスクリプトの既存テストを壊さないことを、このステップのテストで確認する                                                                                                                                       | テンプレートはアンブレラの uv workspace メンバーでもある                                                                                   |
| 実装の中身（引数の組み立て、stderr の分類、flush）は既存の `summarize_via_aim` / `call_aim` を読んで決める。プランには書かない                                                                                                                               | コピー先は同じ関数の複製なので、雛形で決めた契約だけを Step2 が追う                                                                        |

## ルール更新ポイント

- `writing-skill-web/SKILL.md` と `web-patterns-reference.md`: 新しいスキルを作るときの契約を上の決定に更新する。チェックリストに「要約は opt-in」「略記を直書きしない」「PEP 723 と `uv run <script>.py`」「起動注入の失敗で本文を落とさない」「要約・抜粋で本文を外部へ送ることと `OPENROUTER_API_KEY` を meta と本文に書く」を入れる
- 新規のルールファイルは作らない。`registry/meta_field.yaml` のフィールド意味は変えない

## 進め方

- **実行主体**: メインが雛形とテストを直す。テストは `writing-skill-web` の既存 pytest（ネットワークも aim もモックのまま）。
- **TODO化**: 「extract の契約とテスト」「excerpt のモデルと失敗メッセージ」「webref の PEP 723 と起動例」「SKILL.md と web-patterns-reference」の 4 項目。1 項目 1 コミットでなくてよいが、スキル本文の meta 変更はスクリプトと一緒にレビューする。
