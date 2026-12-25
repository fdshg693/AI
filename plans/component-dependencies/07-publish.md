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
- 実際の GitHub API を使った導入は、2026-12-26 に初めて試し、動いた（下の「確認の結果」）。
- push・PR・マージは、ユーザーの指示を得てから行う。サブモジュールを先に、アンブレラを最後にする。
- 新しい skill-tools と古い宣言、古い skill-tools と新しい宣言のどちらの組み合わせでも止まらない（`needs_*` が無ければ `none`、`[bundle]` は Step 1 の修正で無視される）。例外は、Step 1 の修正が無い 0.24〜0.26 で、`templates` が止まる。使っている自分の端末は、先に更新する。
- 0.23 以前への影響は、`workflows` が使えなくなることだけ。

## ルール更新ポイント

- なし。

## 作業単位

- [x] ユーザーの指示を得て公開する
- [x] GitHub source での確認
- [x] 確認で見つけた `--version` の不具合を直す

## 確認の結果（2026-12-26、mac）

変更は着手前にすべて `main` に入っていた。skill-tools は Release を作らないので、これで公開済み。

- `main` の 0.31.3 を GitHub から実行し、`skills install task-tracker` でフックまで、`templates install plans` で `review` まで入った。どちらも `status --exit-code` は 0。
- 0.23.7 でも `skills install task-tracker` と `hooks list` が動いた。
- 上の 4 つは `GITHUB_TOKEN` を渡した結果。無いと 1 回目の導入が API の上限を超えて止まる（報告事項）。
- editable でない導入で `--version` が落ちたので、0.31.4（`tools` の `5f06289`）で直した。0.23.7 でも落ちる、以前からの不具合。

## 進め方

- **実行主体**: メイン。
- 検証: 一時フォルダで `source.type: github` にして、`skills install task-tracker`・`templates install plans`・`status` が動く。公開版 0.23.7 でも `skills install` と `hooks list` が動く。
