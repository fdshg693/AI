---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [x] 残った仕組みの問題（Step 04）。[`round3`](progress/04-round-3.md)・[`round4`](progress/04-round-4.md) の「見つかった仕組みの問題」のうち、直していないもの → 別のプランへ: [改善のラフプラン](../auto-refactor-improvements/rough/01-initial-idea.md)。直したものを除いて書き写した
- [x] 元からある不具合（Step 04）。[`round4` の記録](progress/04-round-4.md)の「元からある不具合」 → 別のプランへ: [不具合のラフプラン](../auto-refactor-found-bugs/rough/01-initial-idea.md)。`report.md` にしか無かった分も含め、今のコードで確かめて書き写した
- [x] 人や別の AI が書いたリファクタの検査への転用（組み替え時）。`gate --commit` はあるが、仕様の JSON を手で書く必要がある。Step 07 の結果を見て、別のプランにするか決める → 別のプランへ: [改善のラフプラン](../auto-refactor-improvements/rough/01-initial-idea.md)の「広げる案」。やるかどうかは未定
- [x] `maintenance/auto-refactor` のテストが PR の CI を約 5 分延ばしている（Step 04 の後）。[ci-policy のラフプラン](../ci-policy/rough/01-initial-idea.md)が扱う → 別のプランへ: ci-policy のラフプランに、測った値も含めて書いてある
- [x] ほかの端末では、取得したあとに `just hooks-update && just sub-agent-hooks-update` が要る（Step 04） → 報告のみ
- [x] agent-mailbox に届いていた 2 件は、ひとまず対応しないとユーザーが決めた（Step 04）。`infra/ai-logs/.gitignore` の該当行の削除と、依頼 `864e6b46` の skill-tools 収集 API の `template` 対応とデプロイ → 報告のみ: 2 件とも、その後 2026-12-25 に済んだ（`infra` の `b87ddee`、収集 API はデプロイ済みで依頼は完了）。template-distribution の Step 5 の結果の確認は、依頼元の Windows 側が行う
- [x] agentflow の claude コアを使うほかのワークフローにも、アカウントの claude.ai コネクタが入る（Step 07）。費用が増え、無人のエージェントに Gmail などのツールが見える。コア側で外すかは未定 → 別のプランへ: [不具合のラフプラン](../auto-refactor-found-bugs/rough/01-initial-idea.md)の「決めたいこと」
- [x] 守りの強さの検査が、テストの起動したサーバーを片付けられていない（Step 07）。`round3` で残った `learning.py ... _serve` の 5 個は、2026-12-25 に止めた → 別のプランへ: [改善のラフプラン](../auto-refactor-improvements/rough/01-initial-idea.md)の「テストの後始末」。今は残っていない
- [x] skill-tools: 値の無い `meta:` を、カタログは「meta なし」と読むが、`needs` は `frontmatter metadata must be a mapping` で落ちる（Step 07）。`s7-pkg` 6 で足した `test_needs.py` の例がこの動きを固定しているので、直すときは一緒に変える → 別のプランへ: [不具合のラフプラン](../auto-refactor-found-bugs/rough/01-initial-idea.md)
- [x] 実装役が「決まりのせいで直せない」と返しても破棄になる（Step 07）。仕様かテストの段階へ戻す案は、直した版でもまだ起きるなら考える → 別のプランへ: [改善のラフプラン](../auto-refactor-improvements/rough/01-initial-idea.md)
- [x] skill-tools: フックの登録ファイルの `hooks` が `{"hooks": []}` のように型違いだと、`status` が一覧を出さずに終了コード 4 で終わる（Step 07）。`status_cmd.py` の `remove_recorded` が投げる `InstallError` を受けていない → 別のプランへ: [不具合のラフプラン](../auto-refactor-found-bugs/rough/01-initial-idea.md)
- [x] pyinspect: Ctrl-C で止めると、キャッシュの横に `<版>.tmp-<pid>` が残る（Step 07）。後始末が `except Exception` なので `KeyboardInterrupt` で動かない → 別のプランへ: [不具合のラフプラン](../auto-refactor-found-bugs/rough/01-initial-idea.md)
- [x] 採用した 7 件に対する任意の改善（Step 07）。[記録](progress/07-targeted-trial.md)の「任意の改善」 → 別のプランへ: [不具合のラフプラン](../auto-refactor-found-bugs/rough/01-initial-idea.md)の「任意」。操作名の分類のテストは Step 07 で足した
- [x] レビューの 1 回目の指摘が、直されないまま 2 回目で採用になる（Step 05 の通し確認、`doc1` の 1）。指摘先が仕様の `files` に無い文書で、直す役には直せない。2 回目のレビューは 1 回目の指摘を知らない。監査の手順で補ったが、仕組みは直していない → 別のプランへ: [改善のラフプラン](../auto-refactor-improvements/rough/01-initial-idea.md)
- [x] 足したテストが仕様と両立しない入力を固定し、直す役が何も変えられずに破棄になる（`doc1` の 2、$0.52）。`round4` の 6 と同じ候補・同じ種類の原因 → 別のプランへ: [改善のラフプラン](../auto-refactor-improvements/rough/01-initial-idea.md)
- [x] `auto-refactor list` の「変更 0 件」は未コミットの件数で、未取り込みの採用コミットがあっても 0 と出る（Step 05） → 別のプランへ: [改善のラフプラン](../auto-refactor-improvements/rough/01-initial-idea.md)
- [x] サブモジュールのポインタをコミットすると、フックが作業ツリーの無関係な `uv.lock` の変更も入れる（Step 05）。`auto-refactor` に限らず起きる → 対応しない（`uv.lock` のフックの仕様。`lefthook-automation.md` に書いてある）。`running-auto-refactor` スキルに、先に `git status` で確かめる手順を書いた

## 完了記録

- **完了範囲**: 直したい場所を指定して安全にリファクタする仕組み（`just auto-refactor`、`maintenance/auto-refactor/`）と、その手順（`running-auto-refactor` スキル）、設計判断（`maintenance/docs/auto-refactor.md`）を作った。agentflow の claude コアに、書き込み範囲の制限、利用上限の判別、エラーの結果の返し方を足した。
- **検証結果**: 欠陥を混ぜた試験で、欠陥の採用は 20 件中 0 件、正しい差分の採用は 10 件中 9 件。`round3` 以降の採用 50 件の監査では、そのまま受け入れるは 48 件、手直しが要るは 2 件、受け入れないは 0 件。文脈を持たないエージェントが、文書だけで 2 サイクルを最後まで回せた。採用 1 件あたりの費用は、場所を指定した本番の試用で $1.81 と、基準の $1.2 を超えた。原因を直した版は 2 件で $0.75 だが、件数が少なく水準とは言えない。
- **計画との差分**: 目的を「大量に回す」から「場所を指定して直す」に変えた（概要の「組み替えの記録」）。費用の基準は満たしていないが、ユーザーと相談して使い続けると決めた。
