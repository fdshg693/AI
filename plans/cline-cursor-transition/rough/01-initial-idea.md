---
type: Rough Plan
status: drafting
---

# ClinePass の終了と、Cursor から Grok Build への移行に対応する（ラフ）

2026-12-28 時点の調査をもとにした下書き。方針はまだ決めていない。

## 何がしたいか（ざっくり）

- ClinePass が終わっても、Cline を指定した設定・ワークフロー・スキルが壊れた案内をしないようにする。
- Cursor の公式文書が Grok Build のものに置き換わったので、知識スキル・設定・フック・ログの読み取りを、今の製品の形に合わせる。
- 2 つは原因も期限も別。Cline は**期限が決まっている**（2027-01-15）。Cursor は期限が見つかっていないが、影響する場所が多い。

## 分かっていること

### ClinePass / Cline

出典: <https://docs.cline.bot/joining-replit.md>

| 日付       | 起きること                                                                   |
| ---------- | ---------------------------------------------------------------------------- |
| 2026-12-16 | 新規登録・クレジットの購入・ClinePass の新規契約と自動更新が止まった（済み） |
| 2027-01-15 | Cline クレジットと ClinePass が終わる。サインインもダッシュボードも止まる    |
| 2027-02-12 | この日までにアカウントのデータが消される                                     |

- Cline 本体（拡張・CLI・SDK）はオープンソースのまま続く。OpenRouter・Vercel AI Gateway・ローカルモデル・各社の API キーで動く。
- 返金の申請は `app.cline.bot/refund-request`。必要なら、終了前にユーザーが行う。

### Cursor → Grok Build

出典: `cursor.com/docs/*` の転送先の `docs.grok.com/build/`

- 面が 2 つある。デスクトップの **Agents Window**（`.cursor/` を使い続ける）と、ターミナルの **`grok`**（`.grok/`）。今までの `cursor-agent`・`agent` は「legacy CLI」と呼ばれている。
- 旧 CLI の終了日は見つからない。2026-12-28 の時点で、旧 CLI（2026.12.23）はログインも実行もできた。
- 旧 CLI からの切り替えは `cursor-agent update --channel grok`、戻すのは `--channel cursor`。`grok --version` が `2.` で始まれば新しい統合 CLI。
- `grok` は `.cursor/` のスキル・ルール・エージェント・MCP・フックを既定で読み、Claude Code の形のスキルとプラグインも読む。ただし `.cursor/rules/` は直下の `*.md` を常に読み、`globs`・`alwaysApply` を無視する。
- フックは書き方が違う。

  |            | Agents Window                                | `grok`                                                                       |
  | ---------- | -------------------------------------------- | ---------------------------------------------------------------------------- |
  | 置き場所   | `.cursor/hooks.json`                         | `.grok/hooks/*.json`（`.cursor/hooks.json`・`.claude/settings.json` も読む） |
  | イベント名 | camelCase                                    | PascalCase                                                                   |
  | そのほか   | 権限系のフックは、応答が不正なら操作を止める | 既定の時間切れは 5 秒。`/hooks-trust` か `--trust` で信頼が要る              |

- 料金は X のサブスクリプションになった。Grok と Composer 2.5 は週ごとの枠に入る。**他社のモデル（Claude・GPT）は枠の外で、API 価格の前払い**（Premium 以上）。旧 Cursor プランは legacy plan として続く。

## 影響する場所

検索で洗い出したもの。詳細プランを書くときに、もう一度確かめる。

| リポジトリ      | ClinePass                                                                                                                                                             | Cursor / Grok Build                                                                                                                                     |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| アンブレラ      | `registry/models.yaml`（`cline-pass/*` の ID・置き換え表・例外）、`maintenance/docs/model-selection.md`、`maintenance/scripts/check/check_model_refs.py` とそのテスト | `registry/ai-tools.yaml`・`models.yaml`・`local-configs.yaml`、`maintenance/docs/hook-distribution.md`・`model-selection.md`、ルートの README（日・英） |
| `skills/`       | `cline-cli-use`・`cline-docs`（`output/` は取得し直す）                                                                                                               | `cursor-*` の 8 スキル。URL と、公式文書・CLI ヘルプの取得スクリプトを含む                                                                              |
| `workflow/`     | `agentflow` の `cores/cline/`、`agentflow-workflows` の設定例・`.env.example`・テスト・`dogfood/model-comparison.md`、`agentflow-cli` スキル                          | `agentflow` の `cores/cursor/`、設定例                                                                                                                  |
| `agent-compat/` | なし（ログの読み取りは契約と関係ない）                                                                                                                                | `docs/differences/cursor.md`・`formats/cursor/`、`agent-hook-kit` の Cursor 対応、`agent-tooling` の参照、`agent-logs` のアダプタ                       |
| `tools/`        | なし                                                                                                                                                                  | `interactive-cli-wrapper`、`ai-usage` の Cursor の使用量、`agents-rules` の出力先、`skill-tools` のフックの登録                                         |

## 気になっている点・迷っている点

### Cline

- **cline コアを残すか。** 残すなら、代わりのプロバイダは OpenRouter が自然（`agentflow` のブリッジは対応済み）。ただし定額から従量に変わる。やめるなら、`agentflow` のコア・設定例・モデルの登録をまとめて消せる。
- 残す場合、費用の上限が今のままで効くか。ClinePass は単価 0 の前提で書かれているので、OpenRouter で単価が正しく入るかを確かめる必要がある。
- `glm-5.3` は「cline コアで確かめた選択肢」として `cline-pass/` の ID で載っている。OpenRouter の ID で確かめ直すか、外すか。
- `cline-pass/*` を設定に書いている人に、`check_model_refs.py` で「使えなくなった」と知らせるか。今の置き換え表は、後継も `cline-pass/` の ID になっている。

### Cursor

- **名前をどうするか。**
  - 案 A: `cursor` のまま中身を更新する。変更は少ないが、`grok` の `.grok/` の設定を表しにくい。
  - 案 B: `grok` を新しいツールとして足し、`cursor` は Agents Window と旧 CLI のものとして残す。設定フォルダもフックの形式も違うので、実態に合う。並行期間は 2 つを保守することになる。
  - 案 C: `grok` に一本化し、`cursor` を消す。旧 CLI がまだ動くので早すぎる。
  - 今のところ B 寄り。旧 CLI の終了日が出たら `cursor` の CLI の部分を消す。
- `.grok/` にも配る必要があるか。`grok` は `.cursor/` も `.claude/` も読むので、**同じフックが二重に動く**おそれがある。先に実機で確かめたい。
- フックの時間切れが既定 5 秒なので、今のフックで足りるか。信頼の操作（`/hooks-trust`）を、`skill-tools` の導入手順でどう案内するか。
- `.cursor/rules/` は今は意図して空にしてある。`README.md` が直下にあるので、`grok` がそれを常時のルールとして読んでしまわないか。
- モデルの選び方。Cursor の complex の基本は `gpt-6.2-sol-high` で、`claude-opus-5-6-high` も登録している。新しい料金では、どちらも枠の外の従量になる。契約が legacy plan のままなら今の決め方でよいのか。
- 旧 CLI が勝手に `grok` へ切り替わるか。`~/.cursor/grok-switch-background.json` という状態ファイルができていたので、自動切り替えの仕組みはありそう。切り替わると、`agent` を呼んでいる `agentflow` と `interactive-cli-wrapper` が影響を受けうる。

### まだ調べていないこと

- `grok` のログの置き場所と形式（`agent-logs` で読めるか）
- `grok -p` の出力と終了コードが、旧 CLI の `agent -p` とどう違うか（`agentflow` の cursor コアが読む形）
- Agents Window のログが、今までの Cursor IDE と同じ場所・同じ形か
- `ai-usage` が使っている Cursor の使用量の取得先が、X のサブスクリプションでも使えるか

## 進め方の案

1. **ClinePass を先に、別のプランで片付ける。** 期限が 2027-01-15 で、判断も「残すか・やめるか」だけなので小さい。変更の中心は `workflow/` と、アンブレラの `registry/models.yaml`。
2. Cursor は、まず `grok` を入れて上の「まだ調べていないこと」を調べる。名前の方針（案 A〜C）は、その結果を見て決める。
3. 方針が決まったら、アンブレラには順序だけを書く薄い親プランを置き、実装は各サブモジュールの `plans/` に分ける。順序は次を想定する。
   1. `skills/`: 知識スキル（ほかの変更の根拠になる）
   2. アンブレラ: `registry/`
   3. `agent-compat/`: フックキット・相違点・ログ
   4. `tools/`: `skill-tools` のフックの登録など
   5. `workflow/`: コア

進行中のプランと重なりうるもの:

- `workflow/` の `agentflow-run-control`: 同じ `agentflow` を変えている。
- `agent-compat/` の `agent-logs-activity`: Cursor のアダプタを旧 CLI の形式で実装する予定。旧 CLI と IDE のログは残るので、このまま進めてよい。`grok` への対応はこちらのプランで扱う。

## 次にやること

- [ ] ユーザーが決める: cline コアを残すか（残すなら OpenRouter の従量でよいか）
- [ ] ユーザーが決める: 契約を legacy plan のままにするか、X のサブスクリプションに移るか（モデルの選び方が変わる）
- [ ] `grok` を使い捨てのプロジェクトで動かし、「まだ調べていないこと」と、フックが二重に動くかを確かめる
- [ ] 結果をもとに `rough/02-*.md` で方針を固めるか、詳細プランに移る
