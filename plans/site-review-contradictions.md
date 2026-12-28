---
type: Plan
status: planning-breakdown
steps:
  implement: todo
  measure: todo
  wrap-up: todo
---

# サイト評価ツールに、画面どうしの食い違いを見つける役を足す

`plans/site-review/`（完了して削除。最後の版は `git show d35714f:plans/site-review/00-overview.md`）の続き。

## やること

`workflow/site-review` の評価に、開いた画面の文章をまとめて見比べる役 `compare` を足す。金額・日時・条件・言葉が画面によって違う所を挙げさせる。

問題を 20 件仕込んだサイト（`workflow/site-review/tests/planted/`）で見つけたのは 15 件で、見落とし 5 件のうち 3 件がこの種類だった（P02 月会費、P05 休館日、P18 会員の呼び名）。`design` が 1 回に見比べるのは 2 画面までなので、見つけられない。

## 読むべきファイル

- `workflow/site-review/AGENTS.md`
- `workflow/site-review/site_review/`（`review.py`・`design.py`・`check.py`・`findings.py`・`ledger.py`）

## 触るファイル

- `workflow/site-review/site_review/compare.py`・`prompts/compare.md`（新規）
- `workflow/site-review/site_review/`（`review.py`・`check.py`・`findings.py`・`ledger.py`・`export.py`・`report.html`・`settings.py`）・`prompts/checker.md`・`config.example.toml`（変更）
- `workflow/site-review/tests/`・`README.md`・`AGENTS.md`（変更）

## 決定事項

| 決定                                                                | 理由                                                                           |
| ------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| 画像でなく、巡回で記録した文章を渡す                                | 全画面を一度に見比べられる。`ai-bot` でも合計 5 万文字ほどで済む               |
| 食い違う文章を 2 つ以上、書いてあるとおりに写させる                 | 写した文章がその画面の記録にあるかをプログラムが確かめられ、作り話が混じらない |
| 直ったかの確認では、前に写した文章が今もあるかを `checker` に伝える | 画像の下のほうにあると、見せた画像だけでは決められない                         |
| `hide` の画面の文章は渡さない                                       | ほかの役割と同じ条件にする                                                     |

## 注意点

- 指示に、仕込んだ問題に寄せた例（会費・休館日・会員の種類）を書かない。書くと、このサイトでだけ良くなる。答えを見たあとに作る役なので、数は割り引いて見る。

## ルール更新ポイント

- `workflow/site-review/AGENTS.md` の役割の表と、「見落としを測る」の値。

## 進め方

メインが進める。偽の AI で全経路を通してから、仕込んだサイトへ 1 回（`--rounds` を含めて最大 $6）流す。どちらもユーザーの了承済み（2026-12-28）。

## 報告事項

前のプランから引き継いだもの。

- [ ] `skills-site` の `ai-chat-apps` の詳細ページに、壊れたリンクが 5 件ある（`SKILL.md` の中の `chatgpt.md` などへの相対リンクが 404）
- [ ] `workflow/agentflow` のテストは、Windows では 13 件失敗する。どれも元からで、期待する値のパスの区切り（`/` と `\`）の違いによる
- [ ] AI の利用上限・過負荷での待ち方が、`workflow/site-review/site_review/ai.py` と `maintenance/auto-refactor/auto_refactor/agents.py` でほぼ同じコードになっている。agentflow の共通層へ移す候補
- [ ] 枠の右端で切れた文字と、下線があるのに押せない文字を測って伝えるようにしたが、AI がそれを指摘するかは確かめていない（この実行で一緒に確かめる）
- [ ] 閉じた折りたたみやメニューの中へ移した修正は、直ったかを確かめられない（README に書いてある）

## 完了記録

（最後に書く）
