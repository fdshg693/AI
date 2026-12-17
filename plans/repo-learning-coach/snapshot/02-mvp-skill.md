---
type: Plan Step
status: ready
---

# Step 2: MVP スキルの実装

> [01-research-learning-approaches.md](01-research-learning-approaches.md) の結果を前提にする。

## やること

1回の起動で「進捗の読み込み（無ければ初回の聞き取り）→ 次の一歩の提案 → 対話（説明・探索／確認質問）→ 進捗の更新と次回の一歩の記録」を行うスキルを作る。

MVP のセッションの流れ（詳細は実装時に SKILL.md へ）:

1. **再開か初回かを判定** — 進捗ディレクトリ（既定 `.learning/`。引数で変更可）を探す。
   - 初回: 学ぶ目的・現在の経験（言語・このリポジトリ）・範囲・1回に使える時間を AskUserQuestion で聞き、範囲の地図（主要な概念・ファイルを 5〜15 項目）を作って保存する。保存先と、git にコミットするか gitignore するかもここで聞く。
   - 再開: 進捗ファイルの「次の一歩」と、前回の確認質問で誤答・未回答だった項目を要約して見せる。
2. **次の一歩を提案** — 地図上の未着手・不確かな項目から、大きさの違う 2〜3 案（必ず「数分で終わる最小の一歩」を1つ含める）を出し、ユーザーに選ばせる。ユーザーが自分の問いを持っていればそれを優先する。
3. **対話** — 選んだ一歩に応じて、説明・探索（ユーザーの質問に答え、追加の問いを引き出す）と確認質問（理解度に合った段階の問い）を往復する。確認質問は出題前に根拠のファイル:行を確定させる。
4. **記録して終える** — 理解度の変化を証拠付きで地図に反映し、セッションログを1件足し、「次の一歩」を更新する。ユーザーが途中で終えたいときも、この記録だけは必ず行う。

## 読むべきファイル・実行推奨Grep

**書式と規約を合わせるため（優先度: 高）**

- 読む: `skills/plugins/cc-knowledge/skills/writing-skill/writing.md`・`bestpractices.md` — 本文の分量、同梱ファイルへの分割、description の書き方
- 読む: `skills/plugins/coding/skills/crafting-learning-prompts/SKILL.md`・`prompt-patterns.md` — AskUserQuestion のラウンド設計と理解度ラベルの書き方を揃える
- 読む: `registry/meta_field.yaml` — `meta` 各フィールドの値

**生成物・検査を把握するため（優先度: 中）**

- 読む: `maintenance/scripts/plugin_meta/generate/generate_skills_catalog_md.py` — CATALOG.md が自動再生成されること（手編集しない）の確認
- 読む: `maintenance/plugin/skills/committing/SKILL.md` — サブモジュール内コミット → アンブレラのポインタ更新の手順

## 触るファイル

### 新規

- `skills/plugins/coding/skills/learning-codebase/SKILL.md` — 起動条件（description）と上記4段の手順。frontmatter の `meta.status: draft`、`version: 0.1.0`
- `skills/plugins/coding/skills/learning-codebase/progress-format.md` — 進捗ファイルの書式の正本。案: `profile.md`（目的・経験・時間・好み）、`map.md`（範囲の概念・ファイルごとの理解度段階・証拠・最終確認日・次の一歩）、`sessions/YYYY-MM-DD-NN.md`（何をしたか・質問と回答・誤解・気づき）
- `skills/plugins/coding/skills/learning-codebase/question-patterns.md` — 理解度段階ごとの確認質問の型（場所を言える／説明できる／挙動を予測できる／変更の影響を言える／自分で変更できる）と、次の一歩の大きさ別の例、技術力別（初学者・経験者・熟練者）の提案の出し分け

### 変更

- `skills/plugins/coding/skills/crafting-learning-prompts/SKILL.md` — 必要なら「リポジトリ固有の理解を対話で深めるなら learning-codebase」の1行と `meta.version` のバンプ（書き換えが要らなければ触らない）
- 生成物（`CATALOG.md`・`.claude-plugin/skill-catalog.json`）は pre-commit に任せる

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                      | 理由                                                                                                                           |
| --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| スキル名は動名詞形の `learning-codebase` を第一候補にし、実装開始時に既存名と衝突しないか確認して確定                                                     | 兄弟スキル（`crafting-learning-prompts` 等）の命名に揃える                                                                     |
| 進捗の既定置き場所は対象リポジトリ直下の `.learning/`。初回に「コミットする／gitignore する／別の場所」を聞き、`.gitignore` は同意を得たときだけ編集する  | 理解度は個人的な情報で、共有リポジトリに勝手に載せない                                                                         |
| 理解度は段階（未着手／触れた／場所を言える／説明できる／予測・変更できる）と、その根拠（自己申告か、確認質問の正答か、日付）を対で記録する                | 進捗の信頼性を保ち、後のセッションで誤答した項目を優先的に復習できるようにする                                                 |
| 「次の一歩」は進捗が空でも、技術力が分からなくても出す。分からない部分は既定（最小の一歩 = README とエントリポイントを一緒に1つ読む）で埋め、そう明示する | 要件の「誰でもいつでも次の一歩」を満たすための下限                                                                             |
| 確認質問は 1 回に 1〜3 問。答えられなくても責めず、ヒント → 一緒にコードを読む、の順で足場をかける                                                        | 試されている感で離脱しないようにする                                                                                           |
| codegraph・AskUserQuestion は「あれば使う」。無い環境では grep/Read と平文の質問で代替する                                                                | 汎用スキルの条件（CLI 必須にしない）と他ツールでの利用                                                                         |
| 進捗は終了時にまとめて書くのではなく、一歩（または確認質問1往復）ごとに `map.md` とセッションログへ追記する                                               | 端末を閉じる等の急な中断でも記録が残るようにする                                                                               |
| 進捗の保存先は引数で絶対パス／作業ディレクトリからの相対パスを受け、題材のパス（範囲）とは別に指定できるようにする                                        | 題材がサブモジュールでもアンブレラのルートから起動でき、保存先を題材のリポジトリ外（ケースの `private/` 等）に置けるようにする |
| 地図の項目数・ログの長さに上限の目安を書く（例: 地図 30 項目、古いログは要約して畳む）                                                                    | 進捗ファイルが肥大化して毎回の読み込みが重くなるのを防ぐ                                                                       |

- 落とし穴: SKILL.md に質問例・書式の全文を書くと長くなる。書式は `progress-format.md`、質問の型は `question-patterns.md` に分け、本文は手順だけにする。
- 落とし穴: `skills/` はサブモジュール。中でコミットしてからアンブレラで `git add skills` する（2段階）。作業前に detached HEAD なら `git switch main`（作業ブランチ運用ならそのブランチ）。
- 落とし穴: description は `crafting-learning-prompts`・`interactive-learning`・`exploring-this-repo` と起動条件が重ならないかを書き終えた時点で読み比べる。
- 落とし穴: 同時に他のエージェントが `skills/plugins/coding/` を触っている可能性がある。生成物の差分に自分以外の変更が混じっていたら戻さない。

## ルール更新ポイント

- 新規ルールファイルは作らない。進捗ファイルの書式は `progress-format.md` を正本とし、SKILL.md からはリンクだけにする。

## 進め方

- **実行主体**: メインエージェントが書く。書き終えたら `writing-skill` の `evaluating.md` の観点で1回だけ自己評価する。
- **TODO化**: (1) SKILL.md、(2) 同梱2ファイル、(3) サブモジュールのコミットとアンブレラのポインタ更新、の3項目。生成物（サブモジュール側 `CATALOG.md`、アンブレラ側 `skill-catalog.json`）がフック後に残ったら `chore(repo): sync generated files after hooks` で追加コミットする。
