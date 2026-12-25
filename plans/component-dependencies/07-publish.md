---
type: Plan Step
---

# Step 7: 公開する

## やること

残りの変更を公開し、GitHub source で確かめる。

## 読むべきファイル・実行推奨Grep

**公開してよいかを確かめるため（優先度: 高）**

- 収集 API の `template` 対応は、2026-12-25 にデプロイと送信の確認が済んでいる（追加の確認は不要）
- 読む: `maintenance/docs/branch-and-pr-workflow.md`

## 触るファイル

### 変更

- 原則なし。確認で見つけた不具合だけを直す

## 決定事項・注意点／落とし穴

- push・PR・マージは、ユーザーの指示を得てから行う。サブモジュールを先に、アンブレラを最後にする。
- 新しい skill-tools と古い宣言、古い skill-tools と新しい宣言のどちらの組み合わせでも止まらない（`needs_*` が無ければ `none`、`[bundle]` は Step 1 の修正で無視される）。例外は、Step 1 の修正が無い 0.24〜0.26 で、`templates` が止まる。使っている自分の端末は、先に更新する。
- 0.23 以前への影響は、`workflows` が使えなくなることだけ。

## ルール更新ポイント

- なし。

## 作業単位

- [x] ユーザーの指示を得て公開する
- [x] GitHub source での確認

## 実行中に判明した変更

- 新しい公開作業は要らなかった。Step 1〜6 の変更は、アンブレラの PR #35（2026-12-25）までに、サブモジュールの分も含めて `main` に入っていた。
- 確認は 2026-12-25 に Windows の空の git リポジトリで行い、直す不具合は無かった。source は `main` の `72f68c2`、skill-tools は `AI-tools` の `main`（0.31.0）と 0.23.7（`e820157`）。
  - 0.31.0: `skills install task-tracker` でフックも登録され、`templates install plans` で `review` も入った。どちらも `status --exit-code` は 0
  - 0.23.7: `skills install`（`task-tracker`・`review`）と `hooks list` が動いた。必須のフックは入らない（この版は `needs_*` を知らない）
- GitHub source は、未認証だと API の上限（60 回/時）に当たって途中で止まった。`GITHUB_TOKEN` を設定すると通った。

## 進め方

- **実行主体**: メイン。
- 検証: 一時フォルダで `source.type: github` にして、`skills install task-tracker`・`templates install plans`・`status` が動く。公開版 0.23.7 でも `skills install` と `hooks list` が動く。
