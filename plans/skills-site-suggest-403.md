---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] 本番の `/api/suggest` が 200 を返すようにする

# スキル公開サイトの AI 提案（`/api/suggest`）の 403 解消 実装プラン

> 2026-12-20 の初回デプロイで見つけた不具合。プランレビューはユーザーの指示で省略した。

## 現状（2026-12-20 に確認）

- 本番の `/api/suggest` は 502 `{"error":"upstream_error","stage":"embedding","upstreamStatus":403}` を返す。OpenRouter が `openai/text-embedding-3-small` の埋め込みの呼び出しを 403 で拒否している。トップページと `/api/search` は正常。
- `stage` と `upstreamStatus` は、原因を調べるために AI-site#11 で足した。本番にはログの保存先（Application Insights）が無い。
- 本番の `OPENROUTER_API_KEY` はローカルの `.env` と同じ値。Windows のローカルからは、同じキーで埋め込みもチャット（`deepseek/deepseek-v4.1-flash-1214`）も成功する。GitHub Actions のビルドでも埋め込みは成功する。
- Static Web App は Free プランで、場所は East Asia（香港）。
- **推測**: 香港からの OpenAI モデルの利用が地域制限で拒否されている。403 の本文は見ていないので未確定。
- OpenRouter で `openai/text-embedding-3-small` を提供しているのは OpenAI と Azure の 2 つ。
- チャットの呼び出しは埋め込みより後なので、本番から通るかはまだ分からない。

## やること

次の順に試し、`/api/suggest` が 200 と提案を返したら終える。

1. **案 A**: 埋め込みのリクエストで、OpenRouter の提供元を Azure だけに固定する（別の提供元への切り替えもしない）。
2. 案 A でも 403 なら、403 の本文を確かめて推測を確定させ、結果をユーザーに報告して次のどちらにするかを決めてもらう。
   - **案 B**: OpenAI 以外の埋め込みモデルに変える（候補: `qwen/qwen3-embedding-8b`・`baai/bge-m3`）。
   - **案 C**: 香港以外のリージョンに Static Web App を作り直す。

終わったら、mac に送った「スキル公開サイトの初回デプロイ」の依頼（ID `b448bbb1-af58-47a6-85dc-9c93cc69026f`、完了済み）に、原因と結果を `agent-mailbox reply` で追記する。送る前にユーザーの了承を得る。

## 読むべきファイル・実行推奨Grep

**埋め込みの呼び出しを確認するため（優先度: 高）**

- 読む: `site/skills-site/api/src/lib/embeddings.js` — リクエストの組み立て。ビルド時と実行時の両方が使う
- 読む: `site/skills-site/api/src/functions/suggest.js` — 失敗した段階を返す処理（`upstreamError`）
- Grep: `provider` を `skills/plugins/topics/skills/openrouter-docs/` で — 提供元の固定（`only`・`allow_fallbacks`）の書き方と、Embeddings API で使えるか

**反映と確認の手順を知るため（優先度: 高）**

- 読む: `site/skills-site/AGENTS.md` の「Azure Static Web Appsへの公開」
- 読む: `maintenance/docs/branch-and-pr-workflow.md` — サブモジュールの PR が先、アンブレラの PR が後

**案 B に進むときに影響範囲を洗い出すため（優先度: 中）**

- Grep: `EMBEDDING_MODEL|EMBEDDING_DIMENSIONS|text-embedding-3-small` を `site/skills-site/` と `registry/` で
- 読む: `registry/models.yaml` の `text-embedding-3-small` と `maintenance/docs/model-selection.md`

## 触るファイル

案 A:

- 変更: `site/skills-site/api/src/lib/embeddings.js` — 提供元の固定
- 変更: `site/skills-site/tests/ai-suggest.test.mjs` — リクエストに提供元の指定が入ることのテスト（`fetchImpl` を差し替える）
- 変更: `site/skills-site/AGENTS.md`

案 B で追加になるもの:

- 変更: `site/skills-site/api/src/lib/embeddings.js` — モデル名と次元数
- 変更: `registry/models.yaml` — 使うモデルの追加
- 変更: `site/skills-site/AGENTS.md` — モデル名の記述

案 C で追加になるもの:

- 変更: `site/skills-site/.env`（gitignore 済み）— 場所とリソース名。既定値も変えるなら `site/skills-site/justfile` と `site/skills-site/infra/`

## 決定事項・注意点

| 決定                                                            | 理由                                                                                               |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| 案 A を先に試す                                                 | 変更が数行で、モデル・次元数・公開 URL が変わらない                                                |
| 案 B・C はユーザーに選んでもらう                                | B は提案の質、C は公開 URL と Azure リソースに影響する                                             |
| 既存の Azure リソースは、ユーザーの了承なしに削除・再作成しない | 元の依頼の条件。C でも新しいリソースを先に作り、動くことを確かめてから古いほうの扱いを決めてもらう |
| 失敗時に全件を LLM に渡すフォールバックは入れない               | `site/skills-site/AGENTS.md` の規約                                                                |

- ローカルでの成功は、香港から通る証拠にならない。必ず本番の URL で確かめる。
- `/api/suggest` は 1 分 10 回までに制限されている。同じ質問の成功結果は 5 分間キャッシュされる。
- 403 の本文を調べるときも、応答にそのまま出さない。キーやアカウントの情報が混ざりうるので、必要な部分だけを取り出す。調査用の出力は、確定したら消す。
- 案 B では、索引とクエリの埋め込みモデルを必ず揃える。次元数の指定を受け付けないモデルもある。提案の質は、日本語と英語の質問で案 A のモデルと比べる。
- `tools/skill-tools` も同じモデルを使うが、独立した実装で、利用者の PC から呼ぶ。このプランでは変えない。
- 案 C では、GitHub Secrets のデプロイ用トークンと、新しいリソースの `OPENROUTER_API_KEY` の設定が改めて要る。古い URL へのリンクも探して直す。
- `windows` ブランチに無関係な未マージのコミットがあれば、main へ反映する前に、一緒に入れてよいかをユーザーに確かめる。

## ルール更新ポイント

- `site/skills-site/AGENTS.md` の「障害時の確認」: 502 のときは応答の `stage` と `upstreamStatus` を見ることと、今回の 403 の原因・対処を追記する
- `site/skills-site/AGENTS.md` の「AIによるスキル提案」: 採用した案に合わせて、提供元の固定またはモデル名を書く
- `registry/models.yaml`: 案 B のときだけ、モデルを先に更新する

## 進め方

- **実行主体**: メインエージェント単独。
- **TODO化**: 「案 A の変更とテスト」「main への反映と本番の確認」「文書の更新」「mac への追記」を 1 項目ずつ。案 B・C に進むと決まったら項目を足し、規模が大きければフォルダ方式に移す。
- **完了条件**: `site/skills-site` のテストと CI が通り、本番の `/api/suggest` が日本語と英語の質問の両方で 200 と 1 件以上の提案を返す。

## 実行中に判明した変更

- 案 A の変更・テスト・`site/skills-site/AGENTS.md` の追記は済み（AI-site の `16836d5`、作業ブランチ `windows`）。`provider` は Embeddings API でも使え、Azure のスラッグは `azure`。
- 検証: `site/skills-site` のテスト 42 件が成功。Azure 固定の実呼び出しは Windows のローカルから成功（1536 次元）。本番からは未確認。
- **案 A では直らなかった**（2026-12-20）。AI-site#12・AI#22 をマージし、本番のビルドが `f422167` になったことを確かめたうえで、日本語・英語の質問とも 502（`stage: "embedding"`・`upstreamStatus: 403`）のまま。
- **原因は地域制限で確定**。本番に一時的な `/api/suggest-diag` を出して調べた（AI-site#13・AI#23）。香港（Cloudflare の `HKG`）からの `openai/text-embedding-3-small` は、提供元を固定しなくても Azure に固定しても、403 `This model is not available in your region.` になる。
- 本番から `qwen/qwen3-embedding-8b`・`baai/bge-m3`・チャットの `deepseek/deepseek-v4.1-flash-1214` は 200。案 B は実行できる。
- 候補の質（公開中の 122 スキル、自作の質問 20 組、正解のスキルが上位 10 件に入った数。ローカルで 1 回測定）:

| モデル（次元数）                       | 日本語 上位10 / 1位 | 英語 上位10 / 1位 |
| -------------------------------------- | ------------------- | ----------------- |
| 今の `text-embedding-3-small`（1536）  | 17 / 13             | 19 / 16           |
| `baai/bge-m3`（1024）                  | 19 / 16             | 19 / 14           |
| `qwen/qwen3-embedding-8b`（4096）      | 20 / 17             | 20 / 20           |
| `qwen/qwen3-embedding-8b`（1024 指定） | 20 / 17             | 20 / 18           |

- ユーザーが案 B（`qwen/qwen3-embedding-8b`・1024 次元）を選んだ。提供元 4 社のベクトルはほぼ同じ（コサイン類似度 0.998 以上）なので、提供元は固定しない。

## 完了記録

- **完了範囲**: 埋め込みモデルの変更、Azure 固定と一時的な `/api/suggest-diag` の削除、`registry/models.yaml`・`site/skills-site/AGENTS.md`・`maintenance/docs/model-selection.md` の更新（AI-site#14・AI#24）。
- **検証結果**: 本番のビルド `7120459` で、`/api/suggest` は日本語 5 問・英語 1 問がすべて 200。日本語 4 問と英語 1 問は、質問に合うスキルを 1 件以上返した。残る 1 問（コミットの手順）は 0 件。`/api/suggest-diag` は 404。サイトのテスト 42 件と CI も成功。
- **計画との差分**: 案 A では直らず、案 B で解決した。
- **残り**: mac への追記（ユーザーの了承待ち）。送ったらこのファイルを削除する。
