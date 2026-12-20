---
type: Plan Step
status: implementing-in-progress
---

# Step 1: 検査で helium の ID を拾えるようにし、agy で実行して確かめる

## やること

- `check_model_refs.py` が `gemini-helium`・`google/gemini-helium` と、effort 付きの `gemini-helium-low` などを拾うようにする。
- agy コアで helium を動かして ID を確かめ、hydrogen と同じ課題で比べて Step 2 で採用するかを決める。

### 実行して確かめること

1. `minimal_agent` を 1 回。effort なしの `gemini-helium` と `options.agy.effort` の組み合わせが通り、`result.json` の `model` が helium になるか（`agy models` は effort 付きの ID しか出さない）。
   プロンプトは自己紹介ではなく、下の題材と同じ `actions_report.py` の不具合の洗い出しにする（`minimal_agent` は読み取り専用）。指摘はメインが裏取りし、確かめたものだけをユーザーに報告する。採用の判断には使わない。
2. `todo_runner` で、helium と hydrogen に下の題材を、effort `low` と `medium` で 1 回ずつ（計 4 回）。最後の検証と採点用テストの結果・複雑度・手直しの行数・反復数・所要時間・1 反復の最大ステップ数とトークンを記録する。

### 比較の題材

[classify-rollup-cleanup.md](../classify-rollup-cleanup.md) のコードとテストの変更を使う（`skills` の `actions_report.py`）。実行待ちの外部チェックを失敗と報告する不具合の修正と、動作を変えない関数の整理の両方を含む。不具合は 2026-12-20 に再現した。

- **目標文**: そのプランの「やること」のうちコードの変更、「変えてはいけない動作」、「先に足すテスト」、切り出した関数を含めて認知的複雑度 15 以下、を書き写す。`static-analysis.md` への記録は含めない（アンブレラ側なので `skills` の worktree に無い）。パスは `skills` からの相対で書く。4 回とも同じ文面にする。
- **採点用テスト**: 実行の前にメインが `temp/` に作る。`classify_rollup` の入出力だけを見て、目標文に書いた動作だけを試す（切り出す関数の名前には依存させない）。直す前のコードで、`PENDING`・`EXPECTED` のケースだけが落ちることを確かめる。エージェントには存在も場所も伝えず、`--verify` にも渡さず、実行後に流す。
- **実行**: `workflow/.claude/skills/agentflow-dogfood/SKILL.md` の手順に従う。`dogfood.py start --repo skills --verify-preset python-package --package plugins/cicd/skills/diagnosing-actions --test-path tests` を、設定ごとに別の `--slug`、同じコミットの `--base` で起動する。`--fix-final-verify` は付けない。
- **後始末**: 採用の可否にかかわらず、条件を満たした中で手直しの最も少ない差分を 1 つ選び、ユーザーの同意を得てから取り込む。残りの worktree は、比較を記録してから消す。どれも条件を満たさなければ取り込まず、`classify-rollup-cleanup.md` をメインのエージェントが実装する。

### 採用の条件

helium が `low` か `medium` のどちらかで次をすべて満たせば採用する。

- 最後の検証と、採点用テストに通る。
- `classify_rollup` と切り出した関数の認知的複雑度が、どれも 15 以下になる。
- 手直しが、同じ effort の hydrogen より多くない。hydrogen が上の 2 つを満たさなければ、この条件は満たしたとみなす。

満たさなければ Step 2 に進まず、結果を添えてユーザーに確かめる（Step 3 は単独で進められる）。

`medium` だけが条件を満たした場合も採用するが、Step 2 で effort `low` を軽い作業に勧めず、見本の effort は `medium` にする。

## 読むべきファイル・実行推奨Grep

**検査の仕組みを確認するため（優先度: 高）**

- 読む: `maintenance/scripts/check/check_model_refs.py` — `_PATTERNS`・`ID_RE`・`find_ids`
- 読む: `maintenance/scripts/tests/test_check_model_refs.py` — 拾う例と、拾わない例

**比較の条件をそろえるため（優先度: 高）**

- 読む: `workflow/agentflow/dogfood/model-comparison.md` の「ファイル分割での 5 コア・9 設定の比較」 — 記録の形（課題は違う）
- 読む: `plans/classify-rollup-cleanup.md` — 題材の仕様と、変えてはいけない動作
- 読む: `workflow/.claude/skills/agentflow-dogfood/SKILL.md` — worktree での実行・記録・取り込み・後始末
- 読む: `workflow/agentflow/AGENTS.md` の agy コアの節 — 上限、effort の衝突、認証

**誤検出を確認するため（優先度: 中）**

- Grep: `gemini-[a-z]`（全サブモジュール） — `gemini-cli`・`gemini-api` など、モデルではない語

## 触るファイル

- 変更: `maintenance/scripts/check/check_model_refs.py` — パターンとコメント
- 変更: `maintenance/scripts/tests/test_check_model_refs.py` — 拾う例（3 形式）と拾わない例（`gemini-cli`・`gemini-api`）
- 変更: `maintenance/docs/model-selection.md` — 「検査」の拾う ID の説明
- 変更: `skills/plugins/cicd/skills/diagnosing-actions/` の `actions_report.py` と `tests/test_actions_report.py` — 選んだ差分の取り込み
- 新規: `workflow/agentflow/dogfood/findings/<run_id>.md` — 実行ごとに 1 ファイル
- 新規（gitignore 済み）: `temp/` に目標文と採点用テスト
- 変更（gitignore 済み）: `workflow/agentflow/config.toml` — 比較用のエイリアスと `limits.agy`。git では戻せないので、変える前に控えを取り、終わったら戻す

## 決定事項・注意点／落とし穴

- **数字の無い ID はファミリー名を列挙して拾う**（今は `helium` だけ）。`gemini-<英字>` をまとめて拾うと、`gemini-cli` や `gemini-api` を誤検出する。
- **`author/model` の「数字を含む」という条件は外さない**。`google/docs` のようなパスを拾ってしまう。helium だけを別の候補として足す。
- **agy は PATH に無い**（この WSL では `~/.gemini/bin/agy`）。`[cores.agy] command` か PATH で指す。
- **effort は必ず明示する**。helium の既定は `high` なので、省略すると hydrogen と条件がそろわない。
- agy の版が 1.5 系から 1.6.1 に上がっている。失敗したら、モデルの問題と決める前に hydrogen でも再現するかを見る。
- 4 回の実行は Google のプランの利用枠を使う。所要時間を比べるので 1 本ずつ動かす。
- 各設定 1 回ずつの結果なので、傾向として扱う。
- **前回の 9 設定の表とは並べない**。課題が違うので、`model-comparison.md` には別の比較として書く。hydrogen も同じ課題で走らせるので、採用の判断には影響しない。
- **4 回が終わるまで、どの差分も取り込まない**。先に取り込むと、後の実行が直した後のコードを読める。

## ルール更新ポイント

- `maintenance/docs/model-selection.md` の「検査」: 数字を含まない ID のモデルを足すときは、パターンにファミリー名も足すと書く。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 検査の修正（1 コミット）、実行による比較、選んだ差分の取り込み（`skills` で 1 コミット）の 3 項目。比較の結果は Step 2 の本文にも反映する。
- **検証**: `maintenance/scripts` のテストと `just models-check`。`model-selection.md` とスクリプトに書いた helium の ID は、Step 2 で登録するまで未登録の警告になる（終了コードは 0）。それ以外の新しい警告が無いことを見る。

## 実行中に判明した変更

- **採用の判定: 採用。effort は `medium`**（2026-12-20）。`medium` の helium が条件をすべて満たした。`low` は認知的複雑度 17 で条件を外した（hydrogen の `low` も 18 で、検証にも落ちた）。[Step 2](02-adopt-helium.md) に反映した。数値は [progress/01-comparison.md](progress/01-comparison.md)。
- 比較の表は、worktree を消す前に残すため、Step 2 ではなくこのステップで `model-comparison.md` に書いた。
- **残り**: 差分の取り込み。候補は helium の `medium`（`dogfood/rollup-helium-medium`）。ユーザーの同意を得てから取り込み、4 つの worktree を消す。
- `minimal_agent` は、設定にある claude・codex の extra が venv に無いと起動前に止まる。`uv run --package agentflow --extra claude --extra codex` で入れた。
