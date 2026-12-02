---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-choosing-guide.md](01-choosing-guide.md) — core/README.md を「選び方ガイド」に作り替える（系統別の比較表・どれも合わないケース）
- [x] [02-readme-scope.md](02-readme-scope.md) — 各テンプレート README に `## 前提と限界` を足し、README 間の「別テンプレート `x` で扱う」を消す
- [ ] [03-check-script.md](03-check-script.md) — 書く場所のルールを検査する `core/check_readmes.py`
- [ ] [04-rules.md](04-rules.md) — core/AGENTS.md・template-create・template-review にルールを入れる

# テンプレートの使いどころガイド 実装プラン - 概要

## 要件

- 各テンプレートを**いつ使うか・いつ使わないか**、どのテンプレートも役に立たないのはどんなケースかが分かるようにする。
- テンプレートの追加・更新・範囲変更があっても説明が崩れない（食い違わない、直す場所が増えすぎない）構成にする。
- 構成の方針はユーザーと合意済み（2026-12-02）。
  - そのテンプレート自体の前提と限界 → 各 README の `## 前提と限界` だけに書く。**他テンプレート名は書かない**
  - テンプレートの選び方、テンプレート同士の線引き、どれも不要なケース → core 直下の選び方ガイド 1 か所だけに書く
  - 今の core/README.md の一覧は選び方ガイドに統合し、別に残さない
  - 比較は 2 つずつではなく系統ごとの表にする
  - ルールは検査スクリプトと template-create / template-review で守らせる

## 実装ステップ

1. [01-choosing-guide.md](01-choosing-guide.md) — core/README.md の `## 一覧` を、場面から選ぶ表・系統別の線引き表・「どれも合わないケース」に作り替える。各 README に散らばっている境界の文はここへ移す
2. [02-readme-scope.md](02-readme-scope.md) — 9 個の README に `## 前提と限界` を追加し、README 冒頭にある他テンプレートとの境界の文を消す
3. [03-check-script.md](03-check-script.md) — ガイドへの記載漏れ・節の有無・節の中の他テンプレート名・「別テンプレート」の言い回しを検査する
4. [04-rules.md](04-rules.md) — core/AGENTS.md の更新手順、template-create の手順8（相手 README への1行追加）、template-review の評価基準を新ルールに合わせる

01 → 02 は順に依存する（境界の文をガイドへ移してから README から消す。逆にすると情報が一時的に消える）。03 は 01・02 の結果がエラー 0 になるように書く。04 は 03 のコマンド名を前提に書く。

## 主要な決定事項

| 決定                                                                                                                                                                                   | 理由                                                                                                                                                                                                       |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 選び方ガイドは新ファイルにせず core/README.md 自体を作り替える                                                                                                                         | core/README.md は「テンプレート本体の一覧と導入方法」として既に入口になっている（[templates/README.md](../../templates/README.md)）。別ファイルにすると一覧と選び方の 2 か所に説明が残る                   |
| 見出し `## 一覧` は残し、その中を系統別の表にする                                                                                                                                      | `README.md#一覧` へのリンクが core/AGENTS.md と template-create にある。アンカーを変えなければリンクを直さずに済む                                                                                         |
| 系統は「計画系（plans / repo-plans / threads）」「学習系（learning-template / applied-quiz / practice-review）」「記録系（knowledge-vault / decisions / spoken-script）」の 3 つ       | 今の README にある境界の文がほぼこの中で閉じている。decisions ⇔ plans、decisions ⇔ applied-quiz、threads ⇔ decisions、practice-review ⇔ knowledge-vault は系統をまたぐ線引きとして表の下に箇条書きで置く   |
| README の `## 前提と限界` には他テンプレート名を書かない。ただし導入上の依存（threads が plans を内包する等）は README の他の節に書いてよい                                            | 依存は導入手順そのもので、README から消すと導入できない。比較・線引きだけをガイドに集める                                                                                                                  |
| 検査は `## 前提と限界` の中の他テンプレート名と、README 全体の「別テンプレート」という言い回しだけに絞る                                                                               | README 全体で他テンプレート名を禁止すると、threads の導入手順や starter 名（`spoken-script-personal-podcast` 等）まで引っかかる                                                                            |
| 検査スクリプトは core 直下に置き、lefthook には載せない                                                                                                                                | フックはアンブレラの `maintenance/lefthook/submodule.yml` で共通管理されており、templates 専用のジョブを足すのはこのプランの範囲外。starter の `check_starters.py` と同じく AGENTS.md の手順で手動実行する |
| 「どれも合わないケース」は具体例で書く（1 回きりの小さな修正、既存の Issue トラッカー等で運用中、AI に読ませる必要がない記録、Markdown で扱えない対象、短期間で捨てるリポジトリ など） | 「向かない」を抽象的に書くと判断に使えない                                                                                                                                                                 |
| README は starter にコピーされないので、starter の検査（`check_starters.py`）には影響しない                                                                                            | `check_starters.py` は「テンプレートの README.md を除く」全ファイルを比較する（[check_starters.py](../../templates/starter/check_starters.py) の docstring）                                               |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `templates/core/check_readmes.py`

### 変更

- `templates/core/README.md`
- `templates/core/*/README.md`（9 個）
- `templates/core/AGENTS.md`
- `templates/.claude/skills/template-create/SKILL.md`
- `templates/.claude/skills/template-review/SKILL.md`

## ルール更新ポイント

- `templates/core/AGENTS.md`: テンプレートの追加・範囲変更時に、選び方ガイドの該当行と README の `## 前提と限界` を直し、`check_readmes.py` を実行する（Step4）
- `templates/.claude/skills/template-create/SKILL.md`: 手順8の「相手の README にも1行足す」を「選び方ガイドの系統表に1行足す」に置き換え、README の構成に `## 前提と限界` を足す（Step4）
- `templates/.claude/skills/template-review/SKILL.md`: 評価基準 2（README との責務分担）に、前提と限界の有無と書く場所のルールを足す（Step4）

## 進め方

メインのエージェントが 01 → 04 の順に進める。各ステップを 1 TODO・1 コミット（templates サブモジュールで `committing` スキルを使い、最後にアンブレラのポインタを更新）にする。プランレビュー（サブエージェントに 1 回）と `snapshot/` の取得を済ませてから着手する。
