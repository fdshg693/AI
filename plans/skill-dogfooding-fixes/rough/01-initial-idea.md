---
type: Rough Plan
status: drafting
---

# skill-dogfooding 自体の不具合修正 ラフプラン

## 何がしたいか（ざっくり）

skill-risk 上位 5 件のドッグフーディング周回（2026-12-22 完了、プランは削除済み）で、周回の進め方そのもの（`maintenance/plugin/skills/skill-dogfooding/` の `SKILL.md` と `scripts/run_dogfood.py`）に不具合が 3 件見つかった。周回中は「1 周 = 1 スキル」を守るため直さずに持ち越したので、ここでまとめて直す。

## 見つかった不具合

1. **本文の `--add-dir` の例が Windows のパス**
   - `SKILL.md` 68 行目付近「`--add-dir C:/C/ai` などでリポジトリを読ませる」。WSL 端末では `/home/seiwan/C/AI` を使った。
   - 端末依存のパスを書かず、「アンブレラのルート（`git rev-parse --show-toplevel`）」のような書き方にする？
2. **入れ子の `claude` を止められない**
   - `run_dogfood.py` の `--disallowedTools`（`EXTERNAL_WRITE_DENY`）は外部への書き込みを止めるだけで、対象スキルが `allowed-tools: Bash(claude *)` を持つと、`dontAsk` 下でも `claude --dangerously-skip-permissions` や広い `--tools` の内側実行が通ってしまう。
   - 外側の `--max-budget-usd` は内側の `claude -p` に効かない。
   - claude-cli-use の周回では、実行まで行うシナリオを諦めて「コマンドの組み立てだけ」で判定した。
3. **`disable-model-invocation: true` のスキルを `NOT INVOKED` と出す**
   - スラッシュコマンド（`/plugin:skill <タスク>`）で起動すると Skill ツールを経由しないので、`run_dogfood.py` の「expected skill ...: INVOKED / NOT INVOKED」（243 行目付近）が NOT INVOKED になる。実際には本文どおりに回答していた。

## 気になっている点・迷っている点

- 2 の対策の候補:
  - 拒否リストに `Bash(claude *)` 系（特に `--dangerously-skip-permissions`）を足す。ただし claude-cli-use のように入れ子実行そのものを試したいスキルでは、実行シナリオが一切できなくなる。
  - 入れ子実行を許すときは本文で「内側に `--max-budget-usd` と読み取り専用の `--tools` を付けさせる」ことを必須にし、`run_dogfood.py` 側では検出（transcript の Bash コマンドを見て警告）だけにする？
  - `claude-cli-use` の `allowed-tools` に `PowerShell(claude *)` も入った（2026-12-23）。拒否リストには `Bash(claude *)` だけでなく `PowerShell(claude *)` 系も要る。
  - 拒否リストのパターンが語順（`claude --model haiku -p ...`）に依存する点も考える。
- 3 の対策の候補: transcript の最初のユーザーメッセージがスラッシュコマンドかを見て「INVOKED (slash command)」とする。`--expect-skill` の判定ロジックをどこまで変えるか。本文 2 節の「スキル名を出さない依頼で自動起動を確かめる」に、`disable-model-invocation` のスキルは当てはまらない旨も書く。
- 直したら `skill-dogfooding` 自体を対象にした周回として台帳（`maintenance/skill-risk/dogfood.yaml`）に記録するか。maintenance のスキルがランキングの対象かを先に確かめる。

## 次にやること

1. `SKILL.md` と `run_dogfood.py` の該当箇所を読み、上の候補を決める。
2. 2 は claude-cli-use で `--dry-run` を使い、拒否リストを足した場合の起動コマンドを確かめる。
3. [plan-writing.md](../../guides/plan-writing.md) のフォーマットで詳細プランに整理する（3 件が独立なら単一ファイルで済むかもしれない）。
