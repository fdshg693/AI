---
type: Plan Step
status: implementing-done
---

# Step 4: 導入手順の切り替えと実地確認

## やること

1. 各テンプレートの導入手順を「`skill-tools templates install <name>` を第一、手動コピーを第二」に改める。
2. アンブレラの `plans/` を最初の利用者として lock の管理下に入れ、遅れている変更を取り込む。
3. 規約文書・スキルの「テンプレートは手でコピーする」という説明を直す。

## 読むべきファイル・実行推奨Grep

**導入手順を直すため（優先度: 高）**

- 読む: `templates/core/*/README.md` の導入手順と、3 つの導入ガイド（Step 1 参照）
- 読む: `templates/core/README.md`「使い方」

**`plans/` を安全に揃えるため（優先度: 高）**

- 実行: `git diff --no-index templates/core/plans plans` — 差分が「整形の違い」と「core にあって手元に無い節」だけか、手元だけの変更が無いかを確かめる
- 実行: `git status` と `plans/*/00-overview.md` の `status` — 他のセッションが `plans/` を編集中でないか

**説明の残りを探すため（優先度: 中）**

- Grep: `コピーして使|templates/core`（`maintenance/`・`docs/`・`README.md`・`skills/plugins/`・`tools/_plugin/`）

## 触るファイル

### 新規

- `skill-tools.templates.lock`（アンブレラのルート） — コミットする

### 変更

- `templates/core/*/README.md`・`templates/core/README.md`・3 つの導入ガイド — 導入と更新の手順
- `plans/` のテンプレート由来のファイル（`AGENTS.md`・`guides/`・`references/`・`lint_plans.py`・`snapshot_plan.py`） — core の現行版に揃える
- `.prettierignore`・`pyproject.toml`（`tool.ruff`） — `plans/` に配られたファイル（`managed` と、`sectioned` の `AGENTS.md`）を整形の対象から外す。ruff は `extend-exclude` に加えて `force-exclude = true` が要る
- `maintenance/docs/repo-layout.md` — 置き場所の表の説明（スキルでもツールでもない点は変わらず、配布は skill-tools が担う）
- `README.md` — lock の説明
- `maintenance/scripts/tests/real_hooks.py` — `plans/README.md` の代わりに `CONTRIBUTING.md` を変更するケースにする
- `templates/.claude/skills/template-create`（雛形を含む）・`template-review` — 導入手順の新しい形
- `maintenance/plugin/skills/exploring-this-repo/SKILL.md`・`changing-skills-and-tools/SKILL.md` — テンプレートを変えるときの入口を VERSIONING.md に

## 決定事項・注意点／落とし穴

| 決定                                                                                                           | 理由                                                                                                                                                                                    |
| -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 手動コピーの手順も残す                                                                                         | テンプレートは skill-tools が無い環境でも使える、という前提を保つ。コピー対象の一覧は `template.toml` と二重になるので、README は「配らないものと、書き換えるもの」だけに縮める         |
| 導入先のフォーマッタから、配られたファイル（`managed`・`sectioned`）を外すよう、導入手順に書く                 | Prettier・ruff が導入先の設定で整形すると、中身が同じでも手元の変更とみなされ、次に上流が変わったとき不要な衝突になる。現に `plans/` と `core/plans` の差分の大半は表の桁揃えと改行位置 |
| `plans/` は `templates install plans` を実行し、衝突として出たファイルの差分を見てから `--theirs-all` で揃える | 記録の無い手動コピーなので、整形の違いも衝突に出る。手元だけの変更は見つかっていないが、あれば先に core へ還元する                                                                      |

- pre-commit は `ruff format {staged_files}` とファイルを明示して渡す。ruff は明示されたファイルに除外を適用しないので、`force-exclude` が無いと整形される。導入手順にも同じ注意を書く。`force-exclude` はリポジトリ全体に効くので、ほかの除外に影響が無いことを確かめる。
- `plans/README.md` は配らないファイルなので、管理外のまま残る。core の README と食い違い続けるため、削除するかをこのステップで決める（参照が無ければ削除）。
- `lint_plans.py` を揃えると、実行中の他のプランで新しいエラーが出る可能性がある。揃えた直後に `uv run plans/lint_plans.py plans` を実行し、揃える前の結果と比べる。
- `templates/plans` はアンブレラの `plans/` への Junction。`templates/` を開いて `templates install plans` を実行しない（アンブレラのルートで行う）。
- 他のリポジトリにある手動コピーの移行は、このプランでは行わない。手順だけを `docs/templates.md` に書く。

## ルール更新ポイント

- `templates/core/VERSIONING.md`: 実地確認で見つかった、版の上げ方・宣言の判断に迷った点を足す。
- `templates/core/AGENTS.md`: README の導入手順の書き方（第一・第二の順、フォーマッタの除外）を 1 項目足す。

## 進め方

- **実行主体**: `plans/` の切り替えはメイン。README 11 個の書き換えは、decisions で形を決めてから残りを並行委任してよい。
- **TODO化**: 「README・導入ガイド」「アンブレラの `plans/`」「規約文書とスキル」の 3 つ。
- 検証: 空のリポジトリに、性質の違う 4 つ（plans・threads・repo-plans・knowledge-vault）を README の手順だけで導入し、それぞれの lint が通る。`skill-tools status` でアンブレラの `plans` が `up-to-date` になり、コミット（整形フックを通す）後も変わらない。

## 計画との差分

- 更新のしかた・手動コピーの共通部分・整形ツールの除外は、11 個の README に書かず `templates/core/README.md`「使い方」に 1 か所だけ置き、各 README からリンクした。
- `threads` の手動コピーだけは、コピーするファイルをコマンドに残した。フォルダごとコピーすると、Junction の `core/threads/planning/` をたどって既存の `threads/planning/` を上書きし得る。
- `plans/README.md` は削除した。参照は `real_hooks.py` だけだった。
- `templates/core/VERSIONING.md` に足すことは無かった。README と導入ガイドは配らないので、版も上げていない。
- 検証の結果は [progress/04-rollout.md](progress/04-rollout.md)。
