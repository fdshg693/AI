---
type: Plan Step
status: ready
---

# Step 01: MVP を作り代表操作を試す

## やること

`temp/oss-notes-mvp/oss/` に入口と短いガイドを置き、実在の OSS（`casey/just`）を題材に次の操作を1回通す。

1. プロジェクトのフォルダを作り、入口ファイルに概要を書く。
2. コードの仕組みについて AI に質問し、回答を記録する。
3. 手元に取得したソースで回答を確認し、確認状態と根拠を記録する。
4. 実在の Issue を1件選んで作業メモを作り、関係する質問とメモを参照する。
5. 振り返りを行い、未確認の回答を拾い、学びを出典リンク付きで昇格させる。

合格条件：入口ファイルから全記録に辿れ、振り返りで拾うべき記録を機械的に列挙でき、試用で詰まった点をこのファイルに書けている。

## 読むべきファイル

- 記録を1件1ファイルで持つ書式の例として [core/decisions/guides/decision-writing.md](../../core/decisions/guides/decision-writing.md)。
- 既存の学習用構造との重なりを確認するため [core/learning-template/guides/02-layout.md](../../core/learning-template/guides/02-layout.md)。

## 触るファイル

- `temp/oss-notes-mvp/oss/AGENTS.md`（新規）— 入口と短いガイド。
- `temp/oss-notes-mvp/oss/just/`（新規）— 入口ファイル、メモ、質問と回答、作業メモ、学び。

## 決定事項

- 題材のソースはスクラッチ領域に shallow clone し、MVP フォルダには入れない。
- 回答の根拠には、取得したコミットのハッシュとファイルパスを書く。コードを読まずに書いた内容は未確認のままにする。
- Issue は `gh` で実在のものを選ぶ。実際の PR 提出は行わず、作業メモは調査中の状態で止める。
- lint、場面の網羅、正式な雛形は作らない。

## ルール更新ポイント

なし。試用で変えた構造は本ファイルの「実行中に判明した変更」節に残し、[00-overview.md](00-overview.md) の決定事項へ反映する。

## 進め方

メインのエージェントがそのまま進める。全体で1つの TODO。
