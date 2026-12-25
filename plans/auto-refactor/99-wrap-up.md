---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [ ] 残った仕組みの問題（Step 04）。[`round3`](progress/04-round-3.md)・[`round4`](progress/04-round-4.md) の「見つかった仕組みの問題」のうち、直していないもの
- [ ] 元からある不具合（Step 04）。[`round4` の記録](progress/04-round-4.md)の「元からある不具合」
- [ ] 人や別の AI が書いたリファクタの検査への転用（組み替え時）。`gate --commit` はあるが、仕様の JSON を手で書く必要がある。Step 07 の結果を見て、別のプランにするか決める
- [ ] `maintenance/auto-refactor` のテストが PR の CI を約 5 分延ばしている（Step 04 の後）。[ci-policy のラフプラン](../ci-policy/rough/01-initial-idea.md)が扱う
- [ ] ほかの端末では、取得したあとに `just hooks-update && just sub-agent-hooks-update` が要る（Step 04）
- [ ] agent-mailbox に届いていた 2 件は、ひとまず対応しないとユーザーが決めた（Step 04）。`infra/ai-logs/.gitignore` の該当行の削除と、依頼 `864e6b46` の skill-tools 収集 API の `template` 対応とデプロイ
- [ ] agentflow の claude コアを使うほかのワークフローにも、アカウントの claude.ai コネクタが入る（Step 07）。費用が増え、無人のエージェントに Gmail などのツールが見える。コア側で外すかは未定
- [ ] `round3` の検査が起動した `learning.py ... _serve` のプロセスが残っていた（Step 07）。守りの強さの検査が、テストの起動したサーバーを片付けられていない
- [ ] skill-tools: 値の無い `meta:` を、カタログは「meta なし」と読むが、`needs` は `frontmatter metadata must be a mapping` で落ちる（Step 07）。`s7-pkg` 6 で足した `test_needs.py` の例がこの動きを固定しているので、直すときは一緒に変える
- [ ] 実装役が「決まりのせいで直せない」と返しても破棄になる（Step 07）。仕様かテストの段階へ戻す案は、直した版でもまだ起きるなら考える
- [ ] skill-tools: フックの登録ファイルの `hooks` が `{"hooks": []}` のように型違いだと、`status` が一覧を出さずに終了コード 4 で終わる（Step 07）。`status_cmd.py` の `remove_recorded` が投げる `InstallError` を受けていない
- [ ] pyinspect: Ctrl-C で止めると、キャッシュの横に `<版>.tmp-<pid>` が残る（Step 07）。後始末が `except Exception` なので `KeyboardInterrupt` で動かない
- [ ] 採用した 7 件に対する任意の改善（Step 07）。[記録](progress/07-targeted-trial.md)の「任意の改善」
- [ ] レビューの 1 回目の指摘が、直されないまま 2 回目で採用になる（Step 05 の通し確認、`doc1` の 1）。指摘先が仕様の `files` に無い文書で、直す役には直せない。2 回目のレビューは 1 回目の指摘を知らない。監査の手順で補ったが、仕組みは直していない
- [ ] 足したテストが仕様と両立しない入力を固定し、直す役が何も変えられずに破棄になる（`doc1` の 2、$0.52）。`round4` の 6 と同じ候補・同じ種類の原因
- [ ] `auto-refactor list` の「変更 0 件」は未コミットの件数で、未取り込みの採用コミットがあっても 0 と出る（Step 05）
- [ ] `mvp1` に、取り込んでいない `execute_remove_locked` の分割（`7668acf27`・`d80067e2d`）が残る（Step 05）
- [ ] サブモジュールのポインタをコミットすると、フックが作業ツリーの無関係な `uv.lock` の変更も入れる（Step 05）。`auto-refactor` に限らず起きる

## 完了記録

（最後のステップで書く）
