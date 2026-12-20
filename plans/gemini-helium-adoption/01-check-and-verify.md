---
type: Plan Step
status: ready
---

# Step 1: 検査で helium の ID を拾えるようにし、agy で実行して確かめる

## やること

- `check_model_refs.py` が `gemini-helium`・`google/gemini-helium` と、effort 付きの `gemini-helium-low` などを拾うようにする。
- agy コアで helium を動かして ID を確かめ、hydrogen と同じ課題で比べて Step 2 で採用するかを決める。

### 実行して確かめること

1. `minimal_agent` を 1 回。effort なしの `gemini-helium` と `options.agy.effort` の組み合わせが通り、`result.json` の `model` が helium になるか（`agy models` は effort 付きの ID しか出さない）。
2. `todo_runner` で、helium と hydrogen に同じファイル分割の課題を、effort `low` と `medium` で 1 回ずつ（計 4 回）。検証の結果・手直しの行数・反復数・所要時間・1 反復の最大ステップ数とトークンを記録する。

### 採用の条件

helium が `low` か `medium` のどちらかで最後の検証に通り、手直しが同じ effort の hydrogen より多くなければ採用する。満たさなければ Step 2 に進まず、結果を添えてユーザーに確かめる（Step 3 は単独で進められる）。

`medium` だけが条件を満たした場合も採用するが、Step 2 で effort `low` を軽い作業に勧めず、見本の effort は `medium` にする。

## 読むべきファイル・実行推奨Grep

**検査の仕組みを確認するため（優先度: 高）**

- 読む: `maintenance/scripts/check/check_model_refs.py` — `_PATTERNS`・`ID_RE`・`find_ids`
- 読む: `maintenance/scripts/tests/test_check_model_refs.py` — 拾う例と、拾わない例

**比較の条件をそろえるため（優先度: 高）**

- 読む: `workflow/agentflow/dogfood/model-comparison.md` の「ファイル分割での 5 コア・9 設定の比較」 — 課題・検証・記録の形
- 読む: `workflow/agentflow/AGENTS.md` の agy コアの節 — 上限、effort の衝突、認証

**誤検出を確認するため（優先度: 中）**

- Grep: `gemini-[a-z]`（全サブモジュール） — `gemini-cli`・`gemini-api` など、モデルではない語

## 触るファイル

- 変更: `maintenance/scripts/check/check_model_refs.py` — パターンとコメント
- 変更: `maintenance/scripts/tests/test_check_model_refs.py` — 拾う例（3 形式）と拾わない例（`gemini-cli`・`gemini-api`）
- 変更: `maintenance/docs/model-selection.md` — 「検査」の拾う ID の説明
- 変更（gitignore 済み）: `workflow/agentflow/config.toml` — 比較用のエイリアスと `limits.agy`。git では戻せないので、変える前に控えを取り、終わったら戻す

## 決定事項・注意点／落とし穴

- **数字の無い ID はファミリー名を列挙して拾う**（今は `helium` だけ）。`gemini-<英字>` をまとめて拾うと、`gemini-cli` や `gemini-api` を誤検出する。
- **`author/model` の「数字を含む」という条件は外さない**。`google/docs` のようなパスを拾ってしまう。helium だけを別の候補として足す。
- **agy は PATH に無い**（この WSL では `~/.gemini/bin/agy`）。`[cores.agy] command` か PATH で指す。
- **effort は必ず明示する**。helium の既定は `high` なので、省略すると hydrogen と条件がそろわない。
- agy の版が 1.5 系から 1.6.1 に上がっている。失敗したら、モデルの問題と決める前に hydrogen でも再現するかを見る。
- 4 回の実行は Google のプランの利用枠を使う。所要時間を比べるので 1 本ずつ動かす。
- 各設定 1 回ずつの結果なので、傾向として扱う。

## ルール更新ポイント

- `maintenance/docs/model-selection.md` の「検査」: 数字を含まない ID のモデルを足すときは、パターンにファミリー名も足すと書く。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 検査の修正（1 コミット）と、実行による比較の 2 項目。比較の結果は Step 2 の本文にも反映する。
- **検証**: `maintenance/scripts` のテストと `just models-check`。`model-selection.md` とスクリプトに書いた helium の ID は、Step 2 で登録するまで未登録の警告になる（終了コードは 0）。それ以外の新しい警告が無いことを見る。
