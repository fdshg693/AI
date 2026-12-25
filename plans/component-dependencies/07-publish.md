---
type: Plan Step
---

# Step 7: 公開する

## やること

残りの変更を公開し、GitHub source で確かめる。

## 読むべきファイル・実行推奨Grep

**公開してよいかを確かめるため（優先度: 高）**

- 読む: `maintenance/docs/branch-and-pr-workflow.md`

## 触るファイル

### 変更

- 原則なし。確認で見つけた不具合だけを直す

## 決定事項・注意点／落とし穴

- 収集 API が `template` を受け取ることは確認済み（2026-12-26 に `event` と `fb` が `sent`）。公開を待つ理由にはならない。
- 実際の GitHub API を使ったテンプレートの導入は、まだ一度も試していない（テストの fake だけ）。下の検証の `templates install plans` が最初の確認になる。
- push・PR・マージは、ユーザーの指示を得てから行う。サブモジュールを先に、アンブレラを最後にする。
- 新しい skill-tools と古い宣言、古い skill-tools と新しい宣言のどちらの組み合わせでも止まらない（`needs_*` が無ければ `none`、`[bundle]` は Step 1 の修正で無視される）。例外は、Step 1 の修正が無い 0.24〜0.26 で、`templates` が止まる。使っている自分の端末は、先に更新する。
- 0.23 以前への影響は、`workflows` が使えなくなることだけ。

## ルール更新ポイント

- なし。

## 作業単位

- [ ] ユーザーの指示を得て公開する
- [ ] GitHub source での確認

## 進め方

- **実行主体**: メイン。
- 検証: 一時フォルダで `source.type: github` にして、`skills install task-tracker`・`templates install plans`・`status` が動く。公開版 0.23.7 でも `skills install` と `hooks list` が動く。
