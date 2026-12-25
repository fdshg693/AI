---
type: Plan Step
---

# Step 1: 方針の文書化

> [00-overview.md](00-overview.md) の続き。

## やること

CI の方針を `maintenance/docs/ci-policy.md` にまとめ、関係する文書とスキルからたどれるようにする。

## 読むべきファイル・推奨Grep

- 文書の書き方と、足すときに更新する場所
  - `maintenance/docs/AGENTS.md`、`maintenance/docs/skill-improving-meta-skills.md`
  - `maintenance/docs/dependency-policy.md` — 方針の文書の粒度の見本
- つなぐ先
  - `maintenance/docs/branch-and-pr-workflow.md` の「main への PR 手順」の 2
  - `maintenance/docs/tool-conventions.md` の「テストの OS 依存」
  - `maintenance/docs/gh-actions-lifecycle.md` の「関連」
  - `maintenance/plugin/skills/meta/SKILL.md` の振り分けの一覧
- 端末の設定に頼って落ちた実例: `maintenance/auto-refactor/tests/conftest.py` の `_git_identity`

## 触るファイル

- 新規 `maintenance/docs/ci-policy.md`
- 変更 `maintenance/docs/branch-and-pr-workflow.md` — サブモジュールの PR をマージする前に、変更したメンバーのテストを手元で流す
- 変更 `maintenance/docs/tool-conventions.md` — 端末の設定に頼らないことを足し、CI の方針へリンクする
- 変更 `maintenance/docs/gh-actions-lifecycle.md` — 相互リンク
- 変更 `maintenance/plugin/skills/meta/SKILL.md` — 振り分けに 1 行足す（`meta.version` を上げる）
- 生成 `maintenance/docs/index.md` — コミット時のフックが作る

## 決定事項・注意点

`ci-policy.md` に書くこと:

- **目標**: PR の全チェックが 5 分以内。1 メンバーのテストは 60 秒以内を目安にする。
- **上限を超えたときの順番**: テストを軽くする → 別ジョブにして並列にする → 関係する変更があるときだけ動かす。`main` や夜間だけに回すのは、マージ前に気づけなくなるので最後の手段。
- **動かす場所**: テストはアンブレラの CI で全メンバー分を動かす。サブモジュールには置かない（uv workspace と `uv.lock` がアンブレラにあり、単独では同じ環境を作れないため）。代わりに、マージ前に手元で流す。
- **`main` への push でも流す理由**（概要の決定事項）。
- **メンバーやジョブを足すとき**: 時間を測る、上限を超えるなら上の順番で扱う。
- **テストの独立性**: git の作者名、`~/.gitconfig`、ログイン状態に頼らない。詳細は `tool-conventions.md` に置き、ここにはリンクだけを書く。

注意点:

- このステップで書くのは、すでに効いている決まりだけにする。別ジョブ、制限時間、警告、必須チェック、定期レポートの説明は、それぞれを実装するステップで足す。まだ無い仕組みを、あるように書かないため。
- 測った秒数は古くなるので、文書には上限と理由だけを書き、実測値の表は載せない。

## ルール更新ポイント

このステップの成果物がそのままルールになる。

## 作業単位

- [x] `ci-policy.md` を作り、`meta` スキルと関係する 3 つの文書からつなぐ

## 進め方

- **実行主体**: メインエージェント。
