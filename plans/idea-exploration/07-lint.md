---
type: Plan Step
status: planning-breakdown
---

# 書式と参照を検査する lint を作る

## やること

標準ライブラリで動く記録の整合性検査を実装する。

## 読むべきファイル

**仕様の正本（高）**: Step 05 の `templates/core/idea-exploration/guides/` と `references/` で書式と最小構成を確認する。

**入出力契約（高）**: Step 06 の `templates/core/idea-exploration/tests/test_lint_idea_exploration.py` で正常・異常系と CLI の期待値を確認する。

## 触るファイル

新規 `templates/core/idea-exploration/lint_idea_exploration.py` と必要なテスト修正。

## 決定事項

`--examples` に対応し、失敗は `path:line: message` と非0終了で伝える。検査とガイドの正本を同期する。

### 完了条件

Step 06 の正常系・異常系と記入例が通り、意図的な不正を検出できる。

### 検査する範囲と実行方法

Step 05 の正本で必須にした項目、種類や状態値、テーマ内の相対リンクを検査する。構文上検出できる違反に限定し、案の妥当性や比較の優劣、候補の数・検討順は判断しない。入力パスが存在しない場合も利用者に分かる形で非0終了する。標準ライブラリのみで `--help` と `--examples` を提供する。

リポジトリルートから、少なくとも次を実行する（CLI の最終引数は Step 05 の配置に応じて Step 06 と同時に確定）。

```bash
uv run python -m unittest discover -s core/idea-exploration/tests
uv run core/idea-exploration/lint_idea_exploration.py --examples core/idea-exploration/references
```

成功時は終了コード 0、不正な一時入力では非0かつ `path:line: message`。`--examples` が導入先と同じ配置の参照例を検査できることを確認する。書式を変えたらガイド・記入例・テスト・検査の対応を同時に更新する。

## ルール更新ポイント

検査対象の定義はガイドを正本とし、実装との対応を明示する。

## 進め方

メインのエージェントがこのステップを1つの TODO として進め、結果を確認する。
