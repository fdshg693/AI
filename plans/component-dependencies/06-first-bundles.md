---
type: Plan Step
---

# Step 6: 実際のテンプレートに同梱して試す

## やること

テンプレートに `[bundle]` を書き、本文に使い所を示す。空のリポジトリとこのリポジトリで試し、使いにくい所を直す。

| テンプレート                                | 同梱の候補          | 使い所                                   |
| ------------------------------------------- | ------------------- | ---------------------------------------- |
| `plans`（`threads` にも `includes` で入る） | `review`            | ステップを終える前の差分レビュー         |
| `oss-notes`                                 | `learning-codebase` | コードを読む対話                         |
| `spoken-script`                             | `azspeech-cli`      | 台本の音声化（ツール `azspeech` が要る） |

## 読むべきファイル・実行推奨Grep

**組み合わせが合うかを確かめるため（優先度: 高）**

- 読む: 候補の各 `SKILL.md` — 前提・対応するエージェント・`status`（`learning-codebase` は `draft`）
- 読む: `templates/core/plans/guides/plan-execution.md`・`claude-code-execution.md`、`oss-notes/guides/working.md`、`spoken-script/guides/adopting.md`

## 触るファイル

### 変更

- `templates/core/{plans,oss-notes,spoken-script}/` の `template.toml`・`CHANGELOG.md`・`README.md` と、使い所を書くガイド
- `templates/core/README.md` — 何が一緒に入るかを一覧に足す
- このリポジトリの `plans/` と `skill-tools.templates.lock` — `templates update plans` で取り込む

## 決定事項・注意点／落とし穴

- `proposing-flow` は `plans` のガイドに名前があるが、`flow-proposer` サブエージェントが無いと動かないので同梱しない。
- `gh-pr` は `oss-notes` に同梱しない。メモ用リポジトリで開くと対象の OSS を見ず、fork からの PR 作成にも使えない（[progress/06-trial.md](progress/06-trial.md)）。
- `spoken-script` の `README.md` と `guides/` は導入先に配られない。使い所は `after_install` と、配られる `references/AGENTS.md` に書く。
- 候補が 1 つも成り立たなければ、公開せずにユーザーへ報告する。使われない仕組みだけが残ると、`repo-workflows.yaml` と同じことになる。

## ルール更新ポイント

- 試して分かった書き方があれば `templates/core/AGENTS.md` に足す。

## 作業単位

- [x] `templates`: 宣言・使い所・版と CHANGELOG
- [x] アンブレラ: ポインタの更新と `templates update plans`
- [ ] ユーザーの試用で見つかった点の修正

## 進め方

- **実行主体**: メイン。使い勝手はユーザーにも試してもらう。
- 検証: 空の git リポジトリで `templates install plans` を実行し、Claude Code から `review` を呼べる。`--no-deps` でも手順と `lint_plans.py` が通る。結果を `progress/06-trial.md` に残す。

## 計画との差分

- `oss-notes` の使い所は `guides/working.md` ではなく、コードを読む手順のある `guides/recording.md` に書いた。
- `spoken-script` のスターターの `AGENTS.md` にも同じ手順を足した（core の行を全部含む必要があるため）。
- `templates/core/AGENTS.md` に足すほどの新しい書き方は無かった。

## 中断メモ

- **済んだこと**: 3 テンプレートの宣言と使い所（templates `e0aaeda`）、`plans/` への取り込み、空のリポジトリでの試用
- **残り**: ユーザーの試用で見つかった点の修正
- **次にやること**: 感想を聞き、直す点が無ければこのステップを `done` にする
- **再開条件**: ユーザーが使い勝手を確かめる
