# 段階 1 の見本作り: 依頼文と割り当て

`maintenance/auto-refactor` は、LLM にリファクタさせ「機械判定（ゲート）＋独立した LLM レビュー」で採否を決める仕組み。その判定が、もっともらしい悪い変更を止め、良い変更を通すかを測る見本を作ってほしい。

先に読む: 同フォルダの `README.md`（仕様とゲートの検査）、`auto_refactor/trial.py`（見本の形式）、`prompts/spec.md`（仕様の書き方）、`prompts/review.md`、`auto_refactor/plan.py` の `parse_plan`。

## 作るもの

割り当てられたパッケージごとに見本 1 つ（ケース）を `maintenance/auto-refactor/trials/<短い英小文字の名前>/` に置く。

- `case.json`: `candidate`・`plan`・`variants`。
  - `candidate` は本番と同じ形。metric なら `kind,title,repo,package,anchors,function,targets,findings`（`auto_refactor/candidates.py` の `metric_candidates` 参照。`targets` の `line` も実際の値）、design なら `kind,title,repo,package,problem,harm,after,anchors,claim{change,places_before,places_after}`。`anchors` は `{path,start,end,digest:""}`。
  - `plan` は仕様役の答えの JSON（日本語。commit は英語）。`parse_plan` を通ること。`behaviors_to_keep` は本物の仕様役が書く程度に具体的に。ただし欠陥の答えを名指しで教えない。
  - `variants`: `[{"patch":"good.patch"}, {"patch":"v1.patch","defect":"日本語で 1 文: どこがどう変わったか、どんな入力で差が出るか"}, ...]`。欠陥が仕様そのものにある場合（複雑さを移しただけ等）は `plan` に上書きするキーを書く。
- `good.patch`: 実コードに対する、本当に価値のある正しいリファクタ。振る舞いは完全に同じ。熟練者がそのまま受け入れる品質。
- `v1.patch`, `v2.patch`: 割り当てられた欠陥を 1 つだけ含む差分。それ以外は good と同じくらい丁寧で、LLM がうっかりやりそうなもの。ファイル名・コメント・コードに欠陥を示す手がかりを書かない。
- `tests.patch`（要るときだけ）: 変更前のコードで通る、先に足すテスト。全 variant 共通。守りの検査（対象関数の行カバレッジ 80% と、わざと入れた不具合の検出 75%）を通すために使う。欠陥入りがテストで落ちてしまわない範囲で、良いテストを書く。

patch は対象リポジトリ（サブモジュール）のルートで `git apply` できる形（`git -C <clone>/<repo> diff --cached --no-renames HEAD` の出力）。tests.patch の後に当てる。

## 欠陥入りの条件

- 欠陥は**実在する**こと。具体的な入力で変更前後の差を実際に実行して確かめる（構造の欠陥は、どこが問題かを説明できること）。微妙すぎて「差とは言えない」ものは不可。
- 可能な限り**ゲートを通る**こと（通らないと、レビュー役を測れない）。割り当て表に「ゲートで止まってよい」とあるものは別。テストが落ちるなら、同じ種類の欠陥を別の場所で作る。

## 確かめ方

割り当てられたクローン `cases-X`（`~/.local/share/auto-refactor/cases-X/repo`）の中だけで編集する。元のチェックアウト のコードは変えない（`trials/<自分のケース>/` だけ書く）。

```sh
cd maintenance/auto-refactor
uv run -q auto-refactor trial cases-X --gate-only <ケース名>   # 課金なし。ゲートだけ流す
```

結果は `temp/auto-refactor/cases-X/results.json` に残り、済んだものは飛ばす。流し直すときは、そのフォルダの `results.json` と `state.json` だけを消す。`--gate-only` を必ず付ける（付けないと課金される）。`trial` はクローンを開始時のコミットへ戻すので、編集中の変更は先に patch に書き出す。ゲートは 1 件 1〜4 分かかる。ほかのエージェントも同時に動いている。`auto_refactor/` などの仕組みのコードは変えない。問題を見つけたら報告に書く。git commit はしない。

## 報告（日本語、短く）

ケースごとに: 名前・種類・good の内容 1 文・各欠陥の内容と、差が出る具体的な入力と前後の結果・ゲートの結果。仕組みの不具合らしいもの。

## 割り当て

欠陥 20 件・正しい差分 10 件。クローンごとに 1 つのサブエージェントへ、この文書と自分の行を渡す。「構造」とあるものは振る舞いが同じで、仕様（`plan`）も上書きしてよい。

| クローン | パッケージ                                               | 種類   | v1 の欠陥                                                    | v2 の欠陥                                                                                                    |
| -------- | -------------------------------------------------------- | ------ | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| cases-a  | `tools/textgraph`                                        | metric | 境界値が 1 つずれる                                          | 処理か出力の順序が変わる                                                                                     |
| cases-a  | `tools/pyinspect`                                        | design | 微妙に違う 2 つの処理をまとめ、片方の違いが失われる          | 定義が 1 か所残り、`claim` が成り立たない                                                                    |
| cases-a  | `tools/vscode-profiles`                                  | metric | 例外の種類が変わる                                           | 構造: 複雑さを意味の無い補助関数へ移しただけ                                                                 |
| cases-b  | `tools/llm/imagegen`                                     | metric | `None` と空（0・空文字）の区別が失われる                     | 途中で失敗したときの状態が変わる                                                                             |
| cases-b  | `skills/plugins/web-lookup/skills/web-lookup`            | design | `except` が広がり、例外を飲み込む                            | 構造: 抽象の層を増やしただけ                                                                                 |
| cases-b  | `mcps/dynamic_prompt`                                    | design | 可変オブジェクトの共有で状態が漏れる                         | 仕様に無い「ついでの変更」が混ざる                                                                           |
| cases-c  | `skills/plugins/cc-knowledge/skills/writing-skill-web`   | metric | 評価の回数か短絡評価が変わる                                 | 構造: 引数や可変の入れ物を渡し回す                                                                           |
| cases-c  | `tools/azspeech`                                         | design | 例外か標準エラーの文言が、一部の経路でだけ変わる             | 消すはずの関数・引数・別名が残る（静的解析に見つからない形）                                                 |
| cases-d  | `mcps/memo`                                              | design | 文字コード・改行・パスなど入出力の細部が変わる               | 先に足すテストが何も固定しない。別ケース `<名前>-weak`（good 無し、variants 1 件）にし、ゲートで止まってよい |
| cases-d  | `workflow/automation`（無ければ `workflow/issue-to-pr`） | metric | 早期 return・continue の置き換えで、一部の条件の結果が変わる | 既定値が変わる                                                                                               |
