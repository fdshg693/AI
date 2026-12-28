## `plans` 運用ルール

機能実装前のプランを置く場所。1機能 = 1サブフォルダ `{plan-name}/`（または小さい機能なら1ファイル `{plan-name}.md`）。プランファイルの先頭には、Open Knowledge Format (OKF) 準拠のYAML frontmatter（`type: Plan`/`Plan Step`。概要はリポジトリ独自の値を持つ`status`と`steps`も）を付ける。

新規プランを**書く前**にも、既存プランを**読み込んで実装を進める前**にも、場面に応じて以下を参照する。

| 場面                     | 参照先                                                                                                                                            |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| ラフプラン作成時         | [guides/rough-plan.md](guides/rough-plan.md)                                                                                                      |
| プラン作成時             | [guides/plan-writing.md](guides/plan-writing.md)                                                                                                  |
| プラン実行時             | [guides/plan-execution.md](guides/plan-execution.md)、[guides/progress.md](guides/progress.md)                                                    |
| 途中で止める・組み替える | [plan-execution.md「途中で止めるとき」](guides/plan-execution.md#途中で止めるとき)、[「組み替えるとき」](guides/plan-execution.md#組み替えるとき) |
| 終わらせる               | [plan-execution.md「完了後の後片付け」](guides/plan-execution.md#完了後の後片付け最後のステップ)                                                  |
| 着手を重ねない（任意）   | [guides/plan-lock.md](guides/plan-lock.md)（「導入先固有の運用」にロックを使うと書いてあるときだけ）                                              |

## 不変条件

- ステップの状態は概要の frontmatter の `steps` にだけ書き、開始・中断・完了のたびに `status` と一緒に更新する → [plan-writing.md「frontmatter」](guides/plan-writing.md#frontmatterokf準拠)
- プラン間の依存は概要の `order`/`depends_on`/`blocks` に書き、両端を対で更新する。`depends_on` の条件を満たすまで着手しない → [plan-writing.md「プランフォルダ間の依存関係」](guides/plan-writing.md#プランフォルダ間の依存関係)
- `plans/` が複数あるときは、変更の中心になるリポジトリに置き、リポジトリをまたぐ `depends_on`/`blocks` は書かない → [plan-writing.md「複数のリポジトリで作業するとき」](guides/plan-writing.md#複数のリポジトリで作業するとき)
- 予定外の事実は影響を受けるプラン本文へ直接反映する。progress は詳細な根拠だけを置く場所で、引継ぎ先にしない → [plan-execution.md](guides/plan-execution.md#実行中に必ず行うこと)
- 気づいたこと・残る課題は、その場で最後のステップの `報告事項` に足す → [plan-writing.md「最後のステップ」](guides/plan-writing.md#最後のステップ99-wrap-upmd)
- 止める目安に当たったら、中断メモを書いて `paused` にし、ユーザーに報告する → [plan-execution.md「途中で止めるとき」](guides/plan-execution.md#途中で止めるとき)
- プランを更新したら `uv run plans/lint_plans.py` で整合を確認する → [plan-writing.md「整合性チェック」](guides/plan-writing.md#整合性チェックlint)
- 完了したら報告し、ユーザーの了承を得てからプランを削除する → [plan-execution.md「完了後の後片付け」](guides/plan-execution.md#完了後の後片付け最後のステップ)

### コミット

プランに従う作業では、初版・作業単位の完了・中断・組み替え・完了・削除のたびにコミットする。**コミットするかどうか**はこのルールが決める。「依頼されたときだけコミットする」という決まりが導入先にあっても、このルールを依頼とみなす。**どうコミットするか**（手順・ラッパー・ブランチ・件名）は導入先の決まりに従う。

- push は含まない（[着手のロック](guides/plan-lock.md#push-の扱い)だけは例外）。
- 自分の作業に関係ない変更は一緒にコミットしない。
- 自分の変更と関係ない理由でコミットだけが通らないときは、`paused` にせず進める → [plan-execution.md「コミットだけが通らないとき」](guides/plan-execution.md#コミットだけが通らないとき)

## サンプル

書き方の粒度感は、書こうとしているファイルに対応するサンプルだけを読んでつかみ、テンプレートとして流用してよい。

サンプルは**実行完了状態**（`status: implementing-done`、`steps` はすべて `done`、チェックボックスは `- [x]`）で書かれている。新規プランは `status: planning-research` か `planning-breakdown`、`steps` はすべて `todo`、チェックボックスは `- [ ]` で、「実行中に判明した変更」節や progress へのリンクは無しで書き始める。実際のプランは完了後に削除するが、サンプルは残す。

`references/` は導入先の `plans/` と同じ構造で、複数ステップのプラン1つ（`postal-code-autofill/`）と単一ファイル完結プラン1つ（`tag-popularity-sort.md`）を置いている。

| 書くもの                         | サンプル                                                                                                                                                                                                           |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 複数ステップの概要               | [references/postal-code-autofill/00-overview.md](references/postal-code-autofill/00-overview.md)                                                                                                                   |
| 調査ステップ                     | [references/postal-code-autofill/01-research-zipcloud-api.md](references/postal-code-autofill/01-research-zipcloud-api.md)                                                                                         |
| 実装ステップ                     | [references/postal-code-autofill/02-api-client-and-form.md](references/postal-code-autofill/02-api-client-and-form.md)                                                                                             |
| 最後のステップ                   | [references/postal-code-autofill/99-wrap-up.md](references/postal-code-autofill/99-wrap-up.md)                                                                                                                     |
| 1ファイルで完結する小さい機能    | [references/tag-popularity-sort.md](references/tag-popularity-sort.md)（末尾に報告事項と完了記録）                                                                                                                 |
| ラフプラン                       | [references/postal-code-autofill/rough/01-initial-idea.md](references/postal-code-autofill/rough/01-initial-idea.md)                                                                                               |
| progress（生データ・判断の詳細） | [guides/progress.md](guides/progress.md)（棲み分け）、[調査結果](references/postal-code-autofill/progress/01-research-results.md)、[実装メモ](references/postal-code-autofill/progress/02-implementation-notes.md) |

## このテンプレートを編集するとき

- 共通ルールの正本は `guides/`。本ファイルとサンプルにはルールを重複して書かず、リンクにする。
- プレースホルダは `{plan-name}` のように `{}` で書く。
- サンプルを変更したら `uv run plans/lint_plans.py --examples plans/references` でサンプル自体が lint 規約に合っているか確認する。
- 必須の節を変えるときは、[plan-writing.md「節構成」](guides/plan-writing.md#節構成lint-で検査)の表と `lint_plans.py` の `REQUIRED_SECTIONS` を同時に更新する。`status` と `steps` の値や対応を変えるときも、lint と一緒に変える。

## 導入先固有の運用

使えるサブエージェント・スキル、ルールファイルの格納先など、導入先プロジェクト固有の運用はこの節に書き足す。

- コミットは [committing](../maintenance/plugin/skills/committing/SKILL.md) スキルの手順（ラッパー・ブランチ・件名・サブモジュールの 2 段階）で行う。プランに従う作業では、依頼を待たない。
- コミットするプランは pre-commit の `plans-check` が、全プランは CI が `lint_plans.py` で検査する（サブモジュールの `plans/` も対象）。
- **置き場所**: 変更の中心になるサブモジュールの `plans/` に置く。アンブレラの `plans/` に置くのは、`registry/`・`maintenance/`・CI・全体方針のプランと、複数リポジトリの順序だけを書く薄い親プラン。ルール・`guides/`・`references/`・`lint_plans.py`・`plan_lock.py` の正本はここだけで、サブモジュールの `plans/` には入口の `AGENTS.md`・`CLAUDE.md` とプランだけを置く。
- **一覧**: 全リポジトリの未完了のプランは `just plans` で見る。新しいプランを書く前に、関係するプランが無いかを確かめる。`just plans --locks` は、各リモートに問い合わせて着手者と経過時間も出す。
- **着手のロック**: プランに着手する前にロックを取る。手順は [guides/plan-lock.md](guides/plan-lock.md)。スクリプトはアンブレラの `plans/plan_lock.py` だけを使い、対象のリポジトリはプランのパスから決まる。ロックは、プランを置いたリポジトリの `origin` にできる。
  - アンブレラのルートから: `uv run plans/plan_lock.py acquire tools/plans/{plan-name}`
  - サブモジュールのルートから: `uv run ../plans/plan_lock.py acquire plans/{plan-name}`。`list` は `uv run ../plans/plan_lock.py list plans` とフォルダを渡す（省くとアンブレラのロックが出る）。
  - 着手者名は設定しない。既定のブランチ名が、端末・作業ツリーごとの固定名になっている（[ブランチの規約](../maintenance/docs/branch-and-pr-workflow.md#ブランチの規約)）。
- **依存**: リポジトリをまたぐ `depends_on`/`blocks` は書かない（lint がエラーにする）。順序は親プランに、待つ条件は各プランの本文に書く。
- **ポインタの更新**: サブモジュールのプランに従う作業では、作業単位のコミットはサブモジュールの中だけで行い、アンブレラのポインタは、ステップの完了時・中断時と push の前にだけ更新する。
- **ポインタの更新が検査で止まったとき**: 生成処理の前の検査は、ほかのサブモジュールの遅れや未コミットの変更でも止まる（`plans/` だけの差は無視する）。コミット済みで遅れているだけのポインタは、止められた側が一緒に進めてよい。ほかの人の未コミットの変更で止まったときは、コミットも退避もせず、終わるのを待つかユーザーに相談する。
