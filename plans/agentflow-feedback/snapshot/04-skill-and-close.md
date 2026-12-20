---
type: Plan Step
status: ready
---

# 04: スキルを直し、FB を解決済みにする

## やること

1. `agentflow-cli` スキルに、FB の 5 点を入れる。

   | FB の指摘                               | 直す場所と内容                                                                                                                                                                         |
   | --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
   | 1. 最悪の費用                           | 「起動する前に決める」の上限。金額で止められるのは claude と、単価のあるプロバイダの cline だけ。ほかは「反復回数 × `max_total_tokens`」を使用量として示す                             |
   | 2. ClinePass の `$0.0000`               | 「結果を読む」の報告。空欄と同じく「取得できなかった」と書く。無料という意味ではない                                                                                                   |
   | 3. 合計トークンの比較                   | 同じ節。モデルを選び直す判断に合計を使わない。大半がキャッシュの読み取りなので、内訳を見る                                                                                             |
   | 4. コア・モデルの目安                   | 「起動する前に決める」のモデル。`model-comparison.md` と `registry/models.yaml` の GitHub の URL を案内する。ID は書き写さない                                                         |
   | 5. 移動・分割の後始末                   | 同じ節の目標。消すもの（使わなくなる import・ヘルパー）と、残る側に足すものを名前で挙げる。`--verify` と `--fix-final-verify` を組で勧める                                             |

2. 02 の新しい表示の読み方（USED の単位、ツールの失敗）を「結果を読む」に 1〜2 行で足す。
3. `meta.version` を上げ、`workflow` の変更をコミットし、アンブレラでポインタを更新する。
4. FB 6 件を `skill-tools feedback resolve` で解決済みにする。

## 読むべきファイル・実行推奨Grep

**書き方の規約を確認するため（優先度: 高）**

- 読む: `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`・`README.md` — 今の本文と「情報源と保守」（仕様を複製しない、相対リンクにしない）
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — スキルを変えるときの手順

**コミットと後始末の手順を確認するため（優先度: 中）**

- 読む: `maintenance/plugin/skills/committing/SKILL.md` — 2 段階のコミット
- 実行: `skill-tools feedback resolve --help` — `--as fixed` には `--fixed-in` が要る

## 触るファイル

- 変更: `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`・`README.md`
- 変更: アンブレラの `workflow` のポインタ（`uv.lock` と、pre-commit が作り直す生成物が変わればそれも）
- 変更（git の対象外）: `tools/skill-tools/fb/` の 6 ファイルの frontmatter（`resolve` が書く。手で編集しない）

## 決定事項・注意点／落とし穴

- 本文にコアごとの上限の値やモデル ID を書かない。正本は `config.example.toml` と `models.yaml` で、README の「複製しない」方針に従う。
- 配布先の agentflow は古い版のことがある。USED 列・トークンの内訳・ツールの失敗は「0.2.31 以降」のように、01・02 を含む版を書く。版は pre-commit が上げるので、コミット後の `pyproject.toml` の値を確かめてから書く。
- 案内する GitHub の URL は `main` を指すので、マージされるまで新しい節は見えない。リンク先のファイル自体は今もある。
- `--fix-final-verify` は `--verify` と一緒でないと意味が無く、`--verify` はユーザーの了承が要る。今ある注意（使い捨ての worktree で使う）を弱めない書き方にする。
- `--fixed-in` は、ツール宛ての 5 件が agentflow の版、スキル宛ての 1 件がスキルの版。`--note` に対応の要点を書く。`gpt-6-luna` を登録しなかったことと、`cost_usd` を 0 のままにしたことも書く。
- `resolve` はコミットの後に行う。FB は git に入らず、この端末にしか無い。

### 完了の確認

- `skill-tools feedback list` の open が 0 件。
- スキルの検査（pre-commit の版・カタログ）と `just models-check` が通る。
- `uv tool install --editable` で入れた `agentflow` の `runs show` に、新しい表示が出る。

## ルール更新ポイント

- スキルの `README.md` の「情報源と保守」に、モデルの目安は `model-comparison.md` を案内するだけで本文に書かないことを足す。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「スキルの本文」「コミットとポインタ」「FB の解決」の 3 項目。push と PR はユーザーに確認してから行う。
- 別のリポジトリに入れてあるスキルのコピー（FB の時点で 1.1.0）は、ここでは更新しない。完了の報告で `skill-tools skills sync` を案内する。
