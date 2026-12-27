---
type: Plan Step
---

# Step 3: 共有リンクをやめ、置き場所の規約を変える

## やること

- 各サブモジュールの `plans/` を、アンブレラへのリンクから実体のフォルダに変える。`infra` には新しく作る。
- 新しい置き場所・ポインタ更新の時期・移行手順を規約に書く。

## 読むべきファイル・実行推奨Grep

**リンクを外す順序を間違えないため（優先度: 高）**

- 読む: `maintenance/scripts/links/core.py` の `sync`・`clean`・`post_checkout` — 宣言から外したリンクは、`info/exclude` の管理ブロックを頼りに `sync` が消す。`post_checkout` の警告は、宣言が残っているリンクにしか出ない
- 読む: `maintenance/docs/repo-layout.md` — Junction の禁止事項と「サブモジュールを単体で開く」

**書き直す説明を漏らさないため（優先度: 高）**

- Grep: `plans`（`*/AGENTS.md`・`*/README.md`・`*/.gitignore`・`*/.links.yaml`・`README*.md`・`registry/device-setup.yaml`・`maintenance/docs/`・`maintenance/plugin/skills/`・`workflow/playwright-app/AGENTS.md`）

## 触るファイル

- 変更: 各サブモジュールの `.links.yaml` — `plans` の宣言を消し（`infra` には元から無い）、`_umbrella/plans` → `plans` を足す
- 新規: 各サブモジュールの `plans/AGENTS.md`・`plans/CLAUDE.md` — 正本への入口
- 変更: 各サブモジュールの `AGENTS.md`、`experiments/.gitignore`（`/plans` の行）・`experiments/README.md`
- 変更: `AGENTS.md`・`README.md`・`README_EN.md`・`plans/AGENTS.md`（「導入先固有の運用」だけ）
- 変更: `registry/device-setup.yaml` — 共有リンクの説明と、`infra` の `plans` を `no_setup` に足す（`infra/` 直下のフォルダは記載が必須で、足さないと `device-setup-check` が落ちる）。`docs/integrations/device-setup.md` は再生成される
- 変更: `registry/models.yaml` — `allow` に `*/plans/**` を足す（`plans/**` と同じ理由）。`maintenance/docs/model-selection.md` の説明もそろえる
- 変更: `maintenance/docs/repo-layout.md`、`committing`・`exploring-this-repo`・`finding-refactor-targets` の `SKILL.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                         | 理由                                                                                                                 |
| ------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------- |
| サブモジュールの `plans/AGENTS.md` には、正本の場所と、読み替え（lint の実行パス）だけを書く                 | 規則の本文を写すと、正本とずれるため                                                                                 |
| 入口は `_umbrella/plans` のリンクで見せる                                                                    | `_umbrella/registry` などと同じ既存の形。サブモジュールだけを開いたときも正本を読める                                |
| プランや入口の文書に書くリンクは、`_umbrella/` を通さず実際の相対パス（`../../plans/guides/...` など）にする | `_umbrella/` はコミットされず、CI のリンク検査で切れるため。`templates/AGENTS.md` の `../maintenance/docs/` と同じ形 |
| 単体で clone した場合に正本が読めないことは許容する                                                          | `committing` などほかの規約も同じ前提のため                                                                          |

- **この端末で実体を作る順序**: `.links.yaml` から宣言を外す → `just links-sync` → `<submodule>/plans` がリンクでないことを確かめる → `plans/AGENTS.md` を書く。リンクのまま書くと、アンブレラの正本 `plans/AGENTS.md` を上書きする。
- **移行の順序（ほかの全端末）**: `just links-clean` → pull・`main` の取り込み（アンブレラと全サブモジュール。`branch-and-pr-workflow.md` の手順）→ `just links-sync`。
  - リンクが残ったまま、`plans/` の実体を持つコミットを取り込むと、macOS ではリンクが実体に置き換わり、Windows の Junction ではリンクの先（アンブレラの `plans/`）が上書きされる（`repo-layout.md`）。
  - 除外の設定（`info/exclude` の `/plans`）が残ると、新しいプランが git に出てこない。移行後に `git -C <submodule> check-ignore plans/AGENTS.md` が何も返さないことを確かめる。
  - 対象の作業ブランチは `mac`・`windows`・`windows2`・`wsl`・`claude-cloud`。ほかの端末はユーザーが行うので、手順を報告に入れる。
- リンクを外すと、サブモジュールを開いて `plans/` を読んでいるほかのセッションから、アンブレラのプランが見えなくなる。実行前に、動いているセッションが無いかユーザーに確かめる。
- `links-clean` は全リンクを消す。`.claude/skills` のスキルも一時的に消えるので、続けて `links-sync` まで行う。
- `SKILL.md` を変えたら `meta.version` を上げる。

## ルール更新ポイント

- `maintenance/docs/repo-layout.md`: 置き場所の判定基準に `plans/` の行を足し、「`plans/` は全サブモジュールで共有」を書き換える。上の移行の順序も書く。
- `plans/AGENTS.md` の「導入先固有の運用」: 置き場所、ポインタ更新の時期（ステップの完了時・中断時・push の前）、生成処理の前の検査に止められたときの扱い（概要の決定事項）、`just plans`、リポジトリをまたぐ依存を書かないこと。
- `committing/SKILL.md`: 「サブモジュールの中を変えたとき」に、プランに従う作業でのポインタ更新の時期と、止められたときの扱いを足す。
- ルートの `AGENTS.md`: 「各サブモジュールの `plans/` も同じ場所を指す」を書き換える。

## 実行中に判明した変更

- 移行のリハーサル（macOS、`tools`・`infra`・`mcps` の使い捨て clone）: 決めた順序で問題なし。リンクを残したまま取り込んでも正本は変わらないが、`links-sync` まで `info/exclude` の `/plans` が残る。Windows は未確認で、報告事項に移した。
- `infra` のコミットの前に、`registry/device-setup.yaml` の `no_setup` を先に直した（検査がアンブレラの作業ツリーを読むため）。

## 作業単位

- [x] 移行の順序を、使い捨ての clone で試す（古いリンクがある状態から新しいコミットへ移る）。Windows での確認はユーザーに頼む
- [x] 9 つのサブモジュールの `.links.yaml`・`plans/`・`AGENTS.md` を変える（サブモジュールごとに 1 コミット）
- [x] アンブレラの規約・スキルの更新と、ポインタの更新

## 進め方

- **実行主体**: メインエージェント。サブモジュールごとの変更は同じ形なので、1 つで確かめてから残りに広げる。
