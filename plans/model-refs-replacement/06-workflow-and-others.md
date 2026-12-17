---
type: Plan Step
status: implementing-done
---

# Step 6: workflow・templates・site

## やること

`workflow/playwright-app` の既定モデルを置き換え、`workflow/issue-to-pr`・`claude-docker`・`automation`、`templates/core`、`site/skills-site` のモデル参照が SSOT と食い違っていないかを確かめる。食い違いがあれば直す。

## 読むべきファイル・実行推奨Grep

**置き換え先を決めるため（優先度: 高）**

- 読む: Step1 の「調査結果」 — OpenAI 直 API の ID、skills-site の埋め込み・要約モデルの扱い
- 読む: `workflow/playwright-app/scripts/vertical_slice/config.py`・`scripts/internal/model_pricing.csv` — `AI_MODEL` の既定と、単価表をどこで使っているか

**影響範囲を確認するため（優先度: 中）**

- Grep: `model_pricing` を `workflow/playwright-app/` — 単価表の読み手と、未知のモデル名のときの挙動（`default` 行）
- 読む: `workflow/issue-to-pr/config.example.toml`・`workflow/claude-docker/config.example.toml` — エイリアス（`haiku`/`sonnet`/`opus`/`fable`）だけで退役 ID は無い。Step7 でエイリアスの解決先を確かめた結果を README に書くかだけ判断する
- Grep: `model` を `workflow/automation/config/*.example.yaml`・`templates/core/` — フル ID が書かれていないか（`workflow/automation/config/timer.yaml` は追跡外のローカル設定なので触らない）

## 触るファイル

### 変更

- `workflow/playwright-app/.env.example`・`scripts/vertical_slice/config.py`（`DEFAULT_MODEL`）・`scripts/internal/model_pricing.csv`（`gpt-5.6-luna` の行を置き換え先の行に）。置き換え先は `gpt-6.1-terra`（`openai-api` surface。playwright-app は `client.responses.create(..., tools=...)` なので terra の「ツール呼び出しは Responses API 必須」を満たす）
- `site/skills-site/api/src/lib/suggest-core.js`（`DEFAULT_MODEL`）・`AGENTS.md`・`FEATURES.md`・`tests/ai-suggest.test.mjs:91` — レコメンドのチャット `minimax/minimax-m3` → `deepseek/deepseek-v4.1-flash-1214`。埋め込み `openai/text-embedding-3-small` は SSOT に載せた（Step2）ので変えない（索引の作り直しは不要、`.github/workflows/skill-site.yml` も変更なし）
- `agent-compat/hooks/agent-tooling/.../adapters/claude/recommend_skills.py`（`DEFAULT_MODEL = "mini-m3"`）と生成物 `hooks/generated/claude/recommend_skills.py` — 今の aim に無い略記なので Step4 の既定 `ds-flash` に揃える（生成物は生成スクリプトで作り直す。手順は `maintenance/docs/hook-distribution.md`）
- `templates/core/plans/guides/claude-code-execution.md` — エイリアス（`model: haiku`）のみで変更不要の見込み。確認だけ

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                             | 理由                                                                                     |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `model_pricing.csv` の単価は SSOT の `evaluated` からではなく、OpenAI 直 API の公表価格を書く（この CSV はアプリのコスト計算に使う実データで、example ではない） | overview の「単価を書かない」は example・README が対象。計算用の表は単価が無いと動かない |
| workflow の Claude Code 系はエイリアスのまま（フル ID に変えない）                                                                                               | エイリアスは Claude Code が最新に解決する。解決先の確認は Step7                          |

- playwright-app にテストがあれば既定モデル名を固定していないか確かめて回す。
- skills-site の埋め込みモデルを変えると、既存の索引（ベクトル）と次元が合わなくなる。置き換える場合は再生成の手順（`site/skills-site/AGENTS.md`）まで含めて、このステップの中の別 TODO にする。置き換えないなら Step2 で SSOT／`allow` に入っている。

## ルール更新ポイント

- `workflow/playwright-app` の README/AGENTS.md にモデルの選び方の説明があれば「既定は `registry/models.yaml` の役割に従う」と 1 行で指す。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: playwright-app・site（必要なら）・確認だけのもの（issue-to-pr/claude-docker/automation/templates）の 3 TODO。サブモジュールごとに 1 コミットし、アンブレラでポインタ更新。

## 実行中に判明した変更

- Step1 の仕分け（[progress/01-research-results.md](progress/01-research-results.md)）を受けて「触るファイル」の置き換え先・対象を確定した。
- 実行時: `model_pricing.csv` の `gpt-6.1-terra` は OpenAI 公式 pricing の Standard・Short（入力 $1.00／出力 $5.00／キャッシュ入力 $0.05）。skills-site の `AGENTS.md`・`FEATURES.md` の minimax 記述も同時に置き換えた。詳細は [progress/06-workflow-and-others-results.md](progress/06-workflow-and-others-results.md)。
