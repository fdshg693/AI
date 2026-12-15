---
type: Rough Plan
status: promoted
---

# 対応対象の FB 8 件（原文）

`tools/skill-tools/fb/` から写した原文。元のファイルは gitignore されたローカルのもので、写した後に削除した（2026-12-16）。扱いは [00-overview.md](../00-overview.md) の表を参照。

## `skills/agentflow-cli/20261215-131708-fb.md`

```text
複数ファイルにまたがる変更では、途中の反復の --verify が失敗するのが普通（移動した後、import を付け替える前など）で、次の反復で直る。「途中の失敗だけで中断せず、最後の反復の VERIFY を見る」と「結果を読む」に書いてあると迷わない。
```

## `skills/agentflow-cli/20261215-135616-fb.md`

```text
(1) max_iterations で止まった後の再開方法（todo.json / NEXT.md を残して同じ目標・同じモデルで再実行すると続きから始まる）と、そのとき --max-iterations は残りの分だけ渡せばよいことを書いてほしい。(2) 反復の数はモデルのタスクの分け方で大きく変わる（haiku は細かく分けた）ので、上限の目安をモデル別に書いてほしい。(3) --verify に Biome などの lint を渡すとき、警告では終了コードが 0 のまま通る。CI が警告でも落とすリポジトリでは biome ci や --error-on-warnings を渡す、という注意が欲しい（Step2 で useImportType の警告がすり抜けた）。
```

## `skills/agentflow-cli/20261215-150021-fb.md`

```text
todo_detail_runner の説明に、plan がタスクに model を付けると components.<c>.model より優先され、execute 用に設定したモデルが使われないことがある点を書いてほしい（実行して初めて気づいた）。また『仕様（共通関数の形・置き換える箇所の表）まで目標文に書き切れる機械的な書き換え』が向いている課題の形だという目安があると、目標文の書き方の判断がしやすい
```

## `skills/claude-logs-investigate/20261214-093935-fb.md`

```text
log-format.md の未確認事項のうち2点を Claude Code 2.1.322 (Linux/WSL2) の実機で確認した。(1) 'claude -p --session-id X' の後に 'claude -p -r X' を実行すると、セッションIDは変わらず同じ X.jsonl に追記される（--output-format json の session_id も X）。(2) cost-state は再開のたびに 0 から数え直される。再開後の最後の cost-state.totalCostUSD は、再開後のプロセス1回分の費用で、結果 JSON の total_cost_usd と一致する。『最後の cost-state がセッションの合計』は再開のあるセッションでは成り立たない。加えて、プロジェクトのフォルダ名は cwd のシンボリックリンクを解決した実パスから作られる（link.dir -> real_dir で起動すると ...-real-dir になる）。
```

## `tools/agent-logs/20261214-093938-fb.md`

```text
Claude Code のセッションを 'claude -p -r <id>' で再開すると cost-state が 0 から数え直されるため、sessions / stats の cost は最後の起動1回分だけになり、セッション全体の費用より小さく出る（2.1.322 で確認。1回目 0.00754、再開後 0.00792 のセッションで cost=0.00792）。cost-state が減った・startTime が変わった箇所で区切って合算するか、スキルの『欠けている値の読み方』に再開セッションの費用は過小になると書いてほしい。
```

## `tools/agentflow/20261215-131704-fb.md`

```text
todo_runner を既存の TypeScript リポジトリ（--workdir はソースのフォルダ、--verify 3 個）で 1 回使った感想。
1. `runs show` の VERIFY 列の失敗理由が、make 経由だと出力の最終行（make: Leaving directory ...）になり、何が落ちたか分からない。失敗したコマンド名を出してほしい（標準出力には出ている）。
2. workdir に置かれる todo.json が、リポジトリ全体の lint（Biome）の整形検査に掛かる。状態ファイルの置き場所を workdir の外にできると、全体の lint をそのまま --verify に渡せる。
3. --commit が dogfood/ で始まるブランチに固定で、ブランチ名に規約のあるリポジトリでは使えない。許可する接頭辞を設定で変えたい。
```

## `tools/agentflow/20261215-135612-fb.md`

```text
todo_runner を haiku で動かすと、worker が作業を『非破壊の小さなタスク』7 つに分け 1 反復 1 タスクで進めたため、検証は毎回通っていたのに max_iterations=4 で止まった（sonnet の同種の課題は 2 反復）。反復の上限をモデルの分け方に依存せず見積もれない。max_iterations で止まったとき、残りのタスク数と『todo.json を残して同じ目標で再実行すれば続きから始まる』ことを終了の表示に出してほしい。また runs show が、続きからの再実行を前の run と結び付けて見せない（2 つの run_id を手で対応付けた）。
```

## `tools/agentflow/20261215-150017-fb.md`

```text
todo_detail_runner: plan が全タスクに model（allowed_models の中の sonnet）を付けると、components.execute.model（haiku）がどのタスクにも効かない。タスクの model が最優先なので、execute のモデルを config で決めたい利用者の意図が planner の判断で黙って上書きされる。plan に『model を付けるのは既定から変える理由があるときだけ』と伝えるか、runs show の冒頭に『execute.model=haiku だが全タスクが sonnet で実行された』と出してほしい。また最後の反復で --verify が失敗しても all_done・exit 0 で終わり、要約行にも目立たない（終了コードを非 0 にする選択肢が欲しい）
```
