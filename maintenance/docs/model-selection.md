---
type: Design Decision
title: モデル選定の SSOT（registry/models.yaml）
description: Explains how this repository decides which AI model to use for which role (simple / daily / complex intelligence floors, cheapest model on the input-price Pareto front from `openrouter-models compare`, the same core as openrouter-site), how registry/models.yaml records the adopted models, the ID each core or tool takes (Claude Code aliases vs full API IDs, Copilot's dotted names, ClinePass, Cursor, agy, OpenRouter), which IDs are unverified, retired IDs and their successors, and the paths exempt from the check. Use before writing or changing a model ID anywhere in the repository (config examples, GitHub Actions, agentflow settings, skill text), when choosing a model for a new tool or workflow, when a model-reference check fires, or when re-evaluating the models.
tags: [repo-wide]
generated: { by: reference_agent/claude-opus-5-5, at: 2026-12-17T00:00:00Z }
status: draft
---

# モデル選定の SSOT（registry/models.yaml）

リポジトリ内で使う AI モデルは、[`registry/models.yaml`](../../registry/models.yaml) を正とする。設定サンプル・GitHub Actions・agentflow の設定・スキル本文にモデル ID を書くときは、先にここを見て、役割に合ったモデルの、そのコア／ツール向けの ID（`surfaces`）を使う。

この SSOT は生成の入力ではなく**検査の入力**（[repo-ssot-pattern](./repo-ssot-pattern.md) の `local-configs.yaml` と同じ扱い）。モデル ID は TOML・JSON・YAML・Markdown に散らばっていて、書式ごとに生成器を持つと保守が重い。代わりに、追跡ファイルに出てくる ID を SSOT と突き合わせて、退役 ID や未登録 ID を見つける（`just models-check`。[検査](#検査just-models-check)）。

## 選定基準

### コスパの物差し

コスパは openrouter-site と同じ手段で測る。`openrouter-models compare --json`（[tools/openrouter](../../tools/openrouter/README.md) の core）が出す、worst-case の per-M 単価と Artificial Analysis の intelligence index の Pareto フロンティアをそのまま使い、独自の算出ロジックは書かない。

- **入力単価軸を主にする**（`compare` の既定 `--price prompt`）。コーディングエージェントはキャッシュ読みを含めて入力トークンが圧倒的に多く、Claude Code の実測では費用の約 3/4 が入力側だった（出力 1 トークンあたり入力約 15 トークン相当）
- 同点に近いときは出力単価軸（`--price completion`）と、ブレンド単価の目安 `15 × 入力 + 出力` で比べる
- サブスクリプション課金のコア（Claude Code ログイン・Codex ログイン・Copilot・ClinePass・Cursor）も OpenRouter の単価を共通の物差しにする。実費は契約形態で変わるので、その差は各モデルの `note` に書く
- **指標の版が変わったら、値を直接比べない。** 下限は公表された平均の変化分だけ換算し、全採用モデルの `evaluated` を同じ版で取り直す（一部だけ取り直すと下限割れの検査が意味を失う）。今の値は Intelligence Index v5.1（2026-12-18 公開）で、v5.0.2 より平均で約 3 点低いため、下限を一律 3 点下げた

### 役割

| 役割      | intelligence 下限 | 用途                                                                   |
| --------- | ----------------- | ---------------------------------------------------------------------- |
| `simple`  | 32                | 要約・分類・定型の書き換え（aim などの単発テキスト処理）               |
| `daily`   | 42                | 通常のコード修正。agentflow の `models.default`、todo_runner の worker |
| `complex` | 55                | 計画・タスク分割・設計・難しいデバッグ                                 |

役割ごとに「下限を満たす Pareto 上の最安」を採る。下限さえ決めれば最安は機械的に決まり、定期的な見直しでも同じ手順で再判定できる。long-context は候補がほぼ 1M 級になったので独立の役割にせず、`daily` に含める。

### 例外

Claude の complex は、最安の `claude-sonnet-5-6` ではなく `claude-opus-5-6` を採る（2026-12-22 決定）。Sonnet 5.6 も下限を満たし単価は半分だが、計画・設計は呼び出しが少なく、失敗したときの手戻りが大きいので、指標が 6 点高い Opus を選ぶ。下限は満たしているので `exception` ではなく `note` に理由を書く。

下限を満たさないモデルを採るとき、または OpenRouter の物差しで測れないモデルを採るときは、そのモデルに `exception` を理由付きで書く（検査がこれを見て誤検知しない）。現在の例外は次のとおり。

- `gemini-3.8-flash` — v5.1 では未計測（v5.0.2 では simple の下限未満）。Google API を直接使う場所（aim の見本、apify-docs の要約スクリプト）での最安として残す。agy では使わない（個人プランの `agy models` の一覧に無い）
- `gpt-6.2-sol` — complex の下限未満。Codex・Cursor の complex の基本。`gpt-6.3-astra` は単価が 4 倍なので、まれに使う高額枠として別に持つ
- `composer-2.5`・`grok-4.7-medium` — 旧 Cursor プランの自社モデルの枠で使い、OpenRouter に無いので下限を当てはめない。Cursor の Gemini 系は不具合報告があるので採らない

Cursor のモデルの選び方は、旧 Cursor プラン（自社モデルと他社モデルの、月ごとの 2 つの枠）を続ける前提で決めている。X のサブスクリプションに切り替えると、他社モデル（`gpt-6.2-sol-high`・`claude-opus-5-6-high`）は枠に入らず API 価格の前払いになるので、Cursor の選び方をやり直す。切り替えは元に戻せない。

## SSOT の書き方

| キー                                  | 中身                                                                                                                                                                                 |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `reviewed_at`・`review_interval_days` | ファイル全体を最後に見直した日と、見直しの間隔。期限を過ぎると検査が警告する                                                                                                         |
| `roles`                               | 役割ごとの `min_intelligence` と用途                                                                                                                                                 |
| `models`                              | 採用モデル。`roles`・`openrouter`（OpenRouter の ID）・`evaluated`（評価日・intelligence・入出力単価・どの軸の Pareto に載ったか）・`exception`・`surfaces`・`note`                  |
| `models[].surfaces`                   | コア／ツールごとの指定 ID。`verified_at` は実 CLI・実 API で ID を確かめた日、`how` は確かめ方（または未確認の理由）。`verified_at` が無いものは**未確認**で、確かめるまで推奨しない |
| `retired`                             | 使ってはいけない ID（`fnmatch` パターン、ID 全体に当てる）と後継・理由。検査でエラーにする                                                                                           |
| `allow`                               | 検査から外すパス（アンブレラ相対の `PurePosixPath.full_match` グロブ）と ID の組。テストのダミー ID・日付付きの検証記録など。理由必須                                                |

`evaluated` の単価・intelligence は「なぜ選んだか」を diff に残すための評価時点の写しで、見直しのたびに上書きする。正確な現在値は openrouter-site か `openrouter-models compare` を見る。

`surfaces` の `core` は agentflow のコア名（`claude`・`codex`・`copilot`・`cursor`・`cline`・`agy`）に加え、ベンダーの API に直接渡す場所の `anthropic-api`・`openai-api`（my-agents・pr-agent・playwright-app など）・`google-api`、OpenRouter 経由のツール（aim / pwq / pwdo）の `openrouter` を使う。

### 役割の外のモデル

`roles` の下限は文章生成の intelligence なので、埋め込みや画像生成には当てはまらない。

- **埋め込み**（`qwen3-embedding-8b`＝skills-site のスキル提案、`text-embedding-3-small`＝skill-tools の横断検索）は `roles: []` と `exception` で `models` に載せる。OpenRouter のモデルカタログ（`/api/v1/models`）には埋め込みが無く、`openrouter` キーに書くと月次レポートが「カタログから消えた」と誤報するので、ID は `surfaces`（`core: openrouter`）にだけ書く
- **特定のツールで役割のモデルより実測が良い文章生成モデル**（`deepseek-v4-flash`。`pwdo` の既定）は `roles: []` と `exception` で `models` に載せ、`exception` に実測と根拠の文書を書く。カタログにあるので `openrouter` キーも書き、消えたら月次レポートに出す。役割のモデルに替えるのは、そのツールの実測を取り直してから
- **特定のコアで動作と成果を確かめた選択肢**（`glm-5.3`。agentflow の cline コア）も `roles: []` と `exception` で載せる。役割の下限を満たすとも、役割のモデルより良いとも確かめていないので、既定のモデルにはしない
- **画像生成**（imagegen の組み込み表）は `models` に載せず、`allow` に `ids` 限定で書く。選定の物差しが無く、採用の判断をこの SSOT で持たないため

### エイリアスとフル ID

- **対話で使う Claude Code**（`claude --model`）はエイリアス `haiku`・`sonnet`・`opus`・`fable` を使う。CLI を更新すれば新しい世代に解決されるので陳腐化しにくい
- **Agent SDK 経由で動かすもの**（agentflow の claude コア・`claude-docker`・`issue-to-pr`）はフル ID（`claude` の surface）を使う。SDK は PATH の `claude` ではなく同梱の Claude Code を使い、エイリアスの解決先がその版で変わるうえ、検査でも気づけない（0.2.134 では `sonnet` が退役済みの Sonnet 5 に解決された）。`fable` は SSOT に無いのでエイリアスのまま。実際に使われた ID は agentflow のログ（`result.json` の `model`）で確かめる
- **API に直接渡す場所**（GitHub Actions など）はフル ID（`claude-sonnet-5-6` 等、`anthropic-api` の surface）を使う
- **Copilot** はドット区切り（`claude-sonnet-5.6`）、**Cursor** は effort の接尾辞付きのハイフン区切り（`claude-opus-5-6-high`）、**ClinePass** は `cline-pass/` 接頭辞と、同じモデルでも表記がコアごとに違う。別のコアの表記を流用せず、そのコアの surface を写す

## 検査（just models-check）

`maintenance/scripts/check/check_model_refs.py` が、アンブレラと全サブモジュールの追跡ファイル（`git ls-files`。Junction は辿らない）からモデル ID らしい文字列を拾い、この SSOT と突き合わせる。

| 種別       | 条件                                                                                                                                        |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| 退役       | `retired[].pattern` に当たる ID（`fnmatch` を ID 全体に。OpenRouter の ID は `author/` の後ろにも当て、`:free` などの接尾辞は外す）。エラー |
| 未登録     | `models[].name`・`openrouter`・`surfaces[].id` のどれでもない ID。ID ごとに件数と出現箇所の例をまとめて警告                                 |
| 期限切れ   | `reviewed_at`、または `surfaces[].verified_at` が `review_interval_days` より古い。警告                                                     |
| 下限割れ   | `evaluated.intelligence` が役割の `min_intelligence` 未満で `exception` が無いモデル（`evaluated` 自体が無いものも）。警告                  |
| 古い allow | どの追跡ファイルにも当たらない `allow[].path`。警告                                                                                         |

拾う ID はプロバイダ別のパターンで決めている。Anthropic（`claude-sonnet-5-6`・Copilot の `claude-sonnet-5.6`、世代が先に来る旧命名の `claude-<世代>-<ファミリー>`）、OpenAI（`gpt-*`・`o4-mini` など）、Google（`gemini-<数字>*` と、数字を含まないファミリーの `gemini-helium*`）、ClinePass（`cline-pass/*`）、Cursor（`composer-*`・`grok-*`）、OpenRouter の `<author>/<model>`（author は tools/openrouter の `DEFAULT_PROVIDERS` に限り、model 部分に数字を含むものか、列挙したファミリー名のものだけ。`openai/codex-action` や `google/docs` のようなパスを拾わないため）。エイリアス（`sonnet` などの単語）は誤検出が多すぎるので拾わない。パターンはスクリプト側に置き、SSOT には置かない（ID の書式はプロバイダの命名規則で、モデルの採否とは別に変わるため）。

数字を含まない ID のモデルを足すときは、スクリプトの `GEMINI_FAMILIES` にファミリー名も足す（Google 以外なら同じ形の列挙を作る）。`gemini-<英字>` をまとめて拾うと、`gemini-cli` や `gemini-api` を誤検出する。

走査しないもの（スクリプトに固定）: 上流ドキュメントのミラー（`**/output/**`）・ロックファイル・`node_modules`・GitHub Agentic Workflows のコンパイル結果（`*.lock.yml`。元の `.md` を見る）・この SSOT 自身。

それ以外で残してよい ID は `allow` に書く。テストのダミー ID、日付付きの検証記録、実装中のプラン（アンブレラの `plans/**` と各サブモジュールの `*/plans/**`）が対象で、`reason` は必須。`ids` を付けるとその ID だけを、付けないとそのパスの ID をすべて外す。

```yaml
allow:
  - path: "**/tests/**"
    reason: Test data uses fixed (often dummy or old) IDs on purpose.
  - path: skills/plugins/x/skills/y/memos/2026-06-eval.md
    ids: [claude-opus-4-8]
    reason: Dated evaluation record; rewriting the ID would make it wrong.
```

実行の場所:

- `just models-check` — 全走査。退役 ID があれば終了コード 1。`--warn-only` で常に 0
- CI（`umbrella-check.yml`）— 全走査。退役 ID があれば失敗する（未登録・期限切れは警告だけ）
- pre-commit — `precommit check` の `model-refs-check` が `--staged`（コミット元のステージ済みファイルの退役 ID だけ）で動き、退役 ID があればコミットを止める。サブモジュールのコミットでも走る。未登録・期限切れの警告は pre-commit に出さない（期限が来た日に全コミットが止まらないように）

## 新しいモデル・ツールを足すとき

1. 役割を決め、`openrouter-models compare --json`（必要なら `--price completion`・`--domains engineering`）で下限を満たす最安を探す
2. 使うコア／ツールで実際に指定できる ID を確かめ、`surfaces` に `verified_at` と `how` を付けて足す。確かめられないなら `verified_at` を付けずに理由を `how` に書く
3. 置き換える古い ID の参照を直す（全サブモジュール）。日付付きの記録・上流の引用は直さず `allow` に `ids` 付きで足す
4. 古い ID を `retired` に後継付きで足し、`just models-check` が 0 で終わることを確かめてから同じ回でコミットする。先に `retired` に足すと、置き換えが済むまで CI と、その ID を含むファイルのコミットが止まる
   - 提供が続いていて、使うのを禁じる理由も無いモデルは、`retired` に入れず `models` から外すだけでよい。日付付きの記録に残る ID は `allow` に `ids` 付きで書く

## 定期更新

SSOT は放っておくと陳腐化するので、月に 1 回見直す。

### 誰が・いつ・何を見るか

- **GitHub Actions**（[`model-refresh.yml`](../../.github/workflows/model-refresh.yml)。毎月 1 日と `workflow_dispatch`）が `maintenance/scripts/check/model_refresh_report.py` を動かし、`openrouter-models compare --json`（入力単価・出力単価の 2 軸）とカタログ一覧を取り直して SSOT と比べる。OpenRouter の Models API は認証不要なのでシークレットは使わない（リクエストは 3 件）
- レポートはジョブのサマリーに毎回出す。次のどれかがあるときだけ、ラベル `model-refresh` の issue を立てる（open の issue があれば本文を差し替えてコメントする）
  - 役割の下限を満たす入力単価軸の Pareto 上の最安が、その役割の採用モデルでない（入れ替え候補）
  - 採用モデルの `openrouter` ID がカタログから消えた
  - 採用している Anthropic のファミリー（opus / sonnet / haiku）に新しい世代が載った（Claude Code のエイリアスの解決先が変わった可能性）
  - `reviewed_at` が `review_interval_days` より古い
- 出力単価軸の最安・Pareto に載る軸の変化・単価や intelligence の変化（5% 未満の単価の揺れは出さない）・SSOT に無いモデルの Pareto 入り・`surfaces[].verified_at` の期限切れは、レポート本文にだけ載せる（値動きのノイズが多い、またはログインが要って Actions で確かめられないため）
- Actions は SSOT を書き換えず、PR も作らない。採用は判断を伴うので、issue を見た人（またはエージェント）が下の手順で直す
- 手元では `just models-refresh-report`（`openrouter-models` が PATH に要る）で同じレポートを出せる。保存した JSON から作るなら `--from-json <compare.json> <compare-completion.json> <list.json>`

Pareto 外の採用モデル（`claude-haiku-5-5` など）の現在の単価はレポートに出ない（`compare` は Pareto 上のモデルしか返さない）。必要なら openrouter-site で見る。

### 更新手順

1. レポートを読み、入れ替え候補・消えたモデル・新世代を確かめる
2. [選定基準](#選定基準)と同じ手順で再判定する（`openrouter-models compare --json`、必要なら `--price completion`・`--domains engineering`）。下限そのものを変えるなら `roles` を直す
   - 採用モデルの intelligence が一律に同じくらい動いていたら、モデルの優劣ではなく指数の目盛りが変わったとみて、入れ替えより先に、動いた分に合わせて下限を直す（Index v5.1 で約 3 下がり、35 / 45 / 58 を 32 / 42 / 55 にした）。下限を変えたら、採用モデルの `evaluated` をすべて同じ日の値に写し直す（取り直せないモデルは前の値と評価日を残し、`note` に書く）。新旧の目盛りが混ざると、下限割れの検査が意味を失う
   - 下限の候補は、役割ごとの最安と例外の数がどう変わるかをレポートで確かめてから決める
3. `registry/models.yaml` を更新する。採用を変えたモデルは `evaluated` を写し直す。変更が無くても `reviewed_at` を今日にする
4. 置き換える古い ID の参照を直してから `retired` に後継付きで足し（禁じる理由の無いモデルは `models` から外すだけ）、`just models-check` が 0 で終わることを確かめる（[新しいモデル・ツールを足すとき](#新しいモデルツールを足すとき)の 3・4 と同じ順）
5. issue を閉じる

### 手元で確かめる ID

ClinePass・Copilot・Cursor・agy の ID と Claude Code のエイリアスの解決先は、ログインやキーが要るので Actions では確かめない。`verified_at` が期限切れになったもの（レポートの「Overdue surface verification」）は手元で次のように確かめ、`verified_at` と `how` を更新する。

- Claude Code のエイリアス: claude コアで `haiku` などを指す agentflow のモデルエイリアス（`config.toml` の `[models.*]`）で `agentflow-workflows minimal_agent --model <エイリアス>` を 1 回動かし、`result.json` の `model` に出る解決後の ID を見る
- Codex: `codex debug models`
- Cursor: `agent --list-models`
- agy: `agy models`。一覧に出るのは effort 付きの ID（`<モデル>-medium` など）だけなので、effort を付けない ID は、agy を指す agentflow のエイリアスで `minimal_agent` を 1 回動かして確かめる
- Copilot・ClinePass: 各 CLI でそのモデルを指定して 1 回動かす（モデル一覧のコマンドが無いもの）。そのコアを指す agentflow のエイリアスで `minimal_agent` を動かしてもよい

## 関連

- [repo-ssot-pattern](./repo-ssot-pattern.md) — SSOT の置き方。この SSOT は生成ではなく検査の入力
- [aim-automation](./aim-automation.md) — 単発テキスト処理でのモデルの段の選び方（simple の主な使い先）
- [repo-layout](./repo-layout.md) — `registry/` をサブモジュールから `_umbrella/registry` の Junction で参照する
