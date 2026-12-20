# 03 の検証結果と完了記録（2026-12-20）

## `skill-search` の手順の実行

手元のインデックスは schema 2 のままだったので、手順 3 の経路も確かめられた。

1. `skill-tools index search --query "Playwrightでブラウザを操作してテストしたい" --kind skill --top 8 --json` → 終了コード 2（schema が古い）
2. `skill-tools index build` → 175 件（スキル 137・フック 14・ツール 24）、`embedded: 175, reused: 0`
3. 同じ検索 → 終了コード 0。8 件すべてスキルで、1 位は `using-playwright-cli`、スコアは 0.0328

未知の引数のメッセージが `unrecognized arguments: ...` で始まることも確かめた（`--knd` で試した。0.21.0 以前の CLI では試していない）。

## GitHub source での所要時間

`fdshg693/ai@main`（e3b4643）を、`GITHUB_TOKEN` を設定して一時的な `--index-path` に 1 回 build した。

- 1 分 37 秒（CPU は 4.3 秒。ほとんどが通信の待ち時間）。175 件すべてを新しく埋め込んだ。
- できたインデックスで「PyPI の配布物の中身を読みたい」を検索すると、1 位は tool `pyinspect`。
- 項目ごとに API を 1 回以上呼ぶので、未認証の上限（60 回/時）では終わらない。

## 完了記録

- 範囲: 01（0.22.0）・02（0.23.0）・03（文書と利用側）のすべて。
- 検証: 上記と [02 の検証](02-search-verification.md)。`tools/skill-tools` の pytest は 857 件成功・4 件スキップ。`index search`・`index build` の説明を再度 Grep し、生成物のほかに直し漏れは無い。
- 差分: 各ステップの「計画との差分」と、概要の「実行中に判明した変更」のとおり。
