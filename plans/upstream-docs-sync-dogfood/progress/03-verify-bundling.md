# Step3 検証記録（束ね・分割と Haiku の要約、scratch）

## 検証用の差分の作り方

Step1 と同じく `refresh_and_diff.py` を import し、`skill_dir` を scratch、`DIFF_DIR_RELATIVE` を `temp/upstream-docs-sync-selftest` に差し替えて `run_target(..., fetch=False)` を呼んだ。古い版は `skills/` の `git show <rev>:<path>` を state に置いた。

- **glob の出力は前回値が無いと「今の出力」を基準にする**（`read_baseline`）。古い版に無いファイルを「追加」として出すには、空のスナップショットを state に置く必要があった。
- `copilot-cli`: `b41e052`（topics/commands 導入前）。help_result.yaml は 1 ファイルの変更、topics/commands の 73 ファイルは全文追加になる。
- `claude-code`: `42b8c2a`（2026-11-10）。Step1 と同じ。

## 実行結果

| 対象          | 差分                      | 束                               | Oversize                       | 標準出力 |
| ------------- | ------------------------- | -------------------------------- | ------------------------------ | -------- |
| `copilot-cli` | 74 ファイル・280KB        | 2（63 件 198KB / 11 件 81KB）    | なし                           | 17 行    |
| `claude-code` | 86 ファイル（片）・15.6MB | 1（llms.txt の差分 1 件、101KB） | llms-full.txt（15.5MB、85 片） | 17 行    |

- `claude-code` の Oversize 行は `ask the user before summarizing` と出ており、手順 4 の文面（「要約せず…ユーザーに確認する」）と合わせて起動元は止まれる。今回はプランで「llms.txt の束だけ要約」と決めてあったので確認は省いた。
- `claude-code` の「largest 5」はすべて llms-full.txt の片で、束に入る llms.txt の差分（101KB）が一覧に出ない。Oversize の片は「大きいもの」の一覧から除くか、束に入るものだけを並べるほうが起動元に役立つ。

## 起動したサブエージェント（手順 4 のみ、すべて haiku）

| 束                       | 所要 / トークン | 返答    |
| ------------------------ | --------------- | ------- |
| copilot-cli `_bundle-01` | 157s / 160k     | 約 20KB |
| copilot-cli `_bundle-02` | 80s / 94k       | 約 10KB |
| claude-code `_bundle-01` | 96s / 115k      | 約 6KB  |

起動元は差分・束ファイルを読んでいない。照合のために `grep` で名前を抜き出し、その結果だけを見た。

## 要約の質（取りこぼし）

`+`/`-` 行から抜き出したフラグ・環境変数・URL のうち、要約に出てこないものを数え、それぞれ差分の該当行で意味を確かめた。

- **claude-code llms.txt**: 追加 64 ページ・削除 9 ページをすべて挙げた。分割・移動（`plugins-reference` → `plugins/*-reference` など）、同じ URL の改題、機能を示す説明文の変化も拾えていた。一見の取りこぼしは照合側の誤り（索引の再構成で同じページが 2 か所に載り `+` 行に出ていた。略記 `-deploy`・`w32` で書かれていた）。
- **copilot-cli bundle 02**（topics 11 件、全文追加）: 照合で漏れたフラグ 8・環境変数 6 は、例の中の他ツールのフラグ（`gh pr create --fill`、`az keyvault … --query`、bwrap の `--keep-caps`）、例の値（`API_TOKEN`）、「`_TRACES_`/`_METRICS_` 版あり」とまとめて書かれた変数だけ。copilot 自身の名前の取りこぼしは 0。
- **copilot-cli bundle 01**（help_result.yaml の変更 + 62 件の全文追加）:
  - help_result.yaml の変更行に出る 46 フラグのうち 13 が要約に無い。11 は使い方の表記だけの変更（`--allow-url[=urls...]` → `--allow-url [<urls>...]`）でノイズ。意味のある取りこぼしは 2 件: `--secret-env-vars` の説明（「出力から伏せる」→「一部の出力で伏せる」）、`--plan` の説明に「`--mode autopilot` と併用」が加わったこと。
  - 全文追加ファイル側の漏れ（`--enable-memory`、`GH_CONFIG_DIR`、`TERM_PROGRAM` など）は、他の設定キーの説明の中で触れられているだけで、その名前自体の項目ではない。
- 意味のある取りこぼしは確かめた範囲で約 40 件中 2 件（約 5%）。プランの目安（1 割超）に届かないので、手順 4 は `haiku` のままでよい。

## 観察（Step4 に反映済み）

- 要約は「全文追加」のファイルで情報を網羅しようとして長くなる（bundle 01 で約 20KB）。手順 5 の特定役にそのまま渡せる大きさだが、束が数十になる対象では起動元のコンテキストに積み上がる。
- 説明文だけの意味の変化（同じフラグの説明の言い回しに機能差が入る）が漏れやすい。
- Haiku は指示どおり差分を引用せず、出力ファイルごとにまとめた。分割片・束の扱いで迷った形跡は無い。

## 後片付け

- `temp/upstream-docs-sync-selftest/` を削除した。
- 本物の `maintenance/plugin/skills/upstream-docs-sync/state/` と `temp/upstream-docs-sync/diff/` の `ls -la` を始めと終わりで比べ、変化なし。`git status` は本プランのファイルだけ。

## 完了記録

- 範囲: copilot-cli（件数の多い差分、束 2）と claude-code（巨大差分、Oversize）を scratch で作り、手順 4 を haiku で回して取りこぼしを数えた。手順 5・6 はしていない。スキルは変えていない。
- 検証: 上の「要約の質」。state・diff フォルダは変化なし。
- 計画との差分: glob の追加を作るのに空のスナップショットが要った（作り方のみ。結果には影響なし）。それ以外は差分なし。
