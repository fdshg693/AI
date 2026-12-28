---
type: Design Decision
title: lefthookによる自動化の最大活用
description: Explains this repository's policy of pushing as much repo-hygiene enforcement as possible into lefthook's pre-commit jobs (regenerating derived files, backfilling SKILL.md defaults, formatting Markdown/Python, blocking on missing meta.version bumps) instead of relying on contributors or agents to remember manual steps. Use when adding a new kind of generated/derived file, a new formatter, or deciding whether a repo-hygiene check belongs in lefthook versus a skill's instructions.
tags: [repo-wide]
generated: { by: reference_agent/cline-glm-5.2, at: 2026-08-09T14:39:30Z }
status: stable
---

# lefthookによる自動化の最大活用

このリポジトリは、リポジトリの衛生（生成物の同期、フォーマット、frontmatterのバージョン管理）をできる限り[`lefthook.yml`](../../lefthook.yml)の`pre-commit`フックへ寄せ、「コミット前に手でXを実行しておく」という運用をスキルの指示として書かない方針を取る。

## 現在の`pre-commit`が自動でやっていること

- `main`への直接コミットのブロック（アンブレラと全サブモジュール。`only: ref: main`で`main`のときだけ走り、merge・rebase中は飛ばす）。作業は`just branch-new`／`branch-switch`で切ったブランチで行い、`main`へはマージで入れる（[repo-layout](./repo-layout.md#作業ブランチアンブレラとサブモジュールで揃える)）。lefthookはWindowsで`run:`をシェルに通さず`echo ... && exit 1`が失敗にならないため、失敗は`just guard-main-branch`経由で返す
- `ai-tools.yaml`由来の各種生成ファイルの再生成（`marketplace.json`×2、`skill-catalog.json`、各`CATALOG.md`、Clineルール、Copilot instructions、READMEのAIツール節。詳細は[ai-tools-config](./ai-tools-config.md)）。複数リポジトリから集める生成物（marketplace・`skill-catalog.json`・READMEのツール節・`registry/`の互換コピー）はアンブレラのコミットでだけ作る。`CATALOG.md`はそれを持つリポジトリのコミットで作る（下の「コミット元の境界」）
- `SKILL.md`の`meta.version`/`meta.description`デフォルト値のバックフィル（コミット元でステージ済みの`SKILL.md`だけ）
- `meta.version`が未バンプのままステージされた`SKILL.md`があればコミットをブロック（[skill-meta-fields](./skill-meta-fields.md) / [skill-md-commits](./skill-md-commits.md)参照）
- スキルの`CHANGELOG.md`の検査（`skill-changelog-check`。`skill-tools skills update`が読めない見出しと、`meta.version`より新しい版をブロックする。同じフォルダに`SKILL.md`があるものだけが対象で、ツールやテンプレートの`CHANGELOG.md`は見ない）。コミット元でステージした`CHANGELOG.md`か`SKILL.md`のスキルだけを index の内容で見る。CI（`umbrella-check.yml`）では全リポジトリを対象にする（[skill-md-commits](./skill-md-commits.md#changelogmdの検査で止まったときの直し方)）
- `repo-tools.yaml`との整合チェック（スキルの`requires_repo_tools`/`requires_install`、およびツール同士の`requires_tools`。`library`辺はworkspace依存と一致）。`**/SKILL.md`・`repo-tools.yaml`・`tools/**`・`agent-compat/**`・`workflow/**`の`pyproject.toml`などがトリガー。影響範囲の列挙（`skill-tool-impact`）はlefthookに繋がない。直すかどうかは判断が要るため、スキル/登録済みツールを含むコミットでは[committing](../plugin/skills/committing/SKILL.md)がエージェントに叩かせる（[skill-tool-relations](./skill-tool-relations.md)）
- `repo-tools.yaml`登録ツールの各フォルダに変更があれば、対応するマニフェスト（Pythonは`pyproject.toml`、Nodeは`package.json`）のpatchバージョンを自動で1つ上げて同じコミットに含める。対象はコミット元のリポジトリにあるツールだけ。index のversionが`HEAD`と違う（手動変更をステージ済み）なら追加バンプしない。マニフェストにステージしていない変更があるときと、パス指定コミット（`git commit -- <path>`）で版上げが要るときは、何も書かずに止まる（[repo-tools-config](./repo-tools-config.md)の消費側4参照）
- ローカル設定ファイルの検査（`registry/local-configs.yaml`。実体が追跡されず gitignore されていること、example が追跡されていること、`deny_patterns` に一致する追跡ファイルが無いこと）。ステージ済みの差分ではなく全リポジトリの index を見るので、毎コミット走る（lefthook のジョブに `glob` を付けない）。CI（`umbrella-check.yml`）でも同じ検査を走らせる（[repo-layout](./repo-layout.md#ローカル設定ファイル)）
- モデル参照の検査（`registry/models.yaml` の `retired` に当たる ID がステージ済みファイルにあればブロック。`allow` に載せた記録・テストは除く）。サブモジュールのコミットでも走る。未登録 ID・見直し期限切れの警告は出さない（期限が来た日に全コミットが止まらないように）。全走査は CI と `just models-check`（[model-selection](./model-selection.md#検査just-models-check)）
- ステージ済みYAMLの重複キーの検査と、`registry/repo-tools.yaml`・`registry/local-configs.yaml`がステージされたときの昇順・重複の検査（`yaml-keys-check`。読めないYAMLも失敗。自動修正はしない）。CI（`umbrella-check.yml`）では全リポジトリの追跡中のYAMLを対象にする（[repo-ssot-pattern](./repo-ssot-pattern.md#一覧の並び順)）
- ステージ済みの`plans/`のファイルが属するプランの検査（`plans-check`。アンブレラでもサブモジュールでも、コミット元の`plans/`を見る。削除も見る）。アンブレラの`plans/lint_plans.py`を、`plans/`のフォルダごとに`--only`付きで呼ぶ。対象は各リポジトリ直下の実体の`plans/`だけで、リンクの`plans/`と`templates/core/plans/`は含まない（[`plans/roots.py`](../scripts/plans/roots.py)）。`--only`を使うのは、ほかのエージェントが書きかけのプランに、無関係なコミットを止めさせないため。lint は index ではなく作業ツリーを読むので、プランの一部だけをステージしたコミットでは、未ステージの内容で判定される。全リポジトリの全プランの検査は CI（`umbrella-check.yml`の`check_plans --all`）で行う
- ステージした変更で新しく切れたローカルリンクの検査（`text-links-check`。[textgraph](../../tools/textgraph/README.md)の`check --staged`）。どのファイルの削除・移動でも、触っていない文書のリンクが切れうるので、毎コミット走る。見るのはコミット元のリポジトリだけで、変更前からある切れでは止めない。切れがあればコミットを止め、textgraph が動かなかったとき（`tools`が未取得、編集途中の構文エラー、例外）は警告だけにする。検査は`tools`の作業ツリーのコードで動くので、ほかのエージェントの書きかけで全員のコミットを止めないため。CI（`umbrella-check.yml`）では全リポジトリの全文書を調べ、どちらも失敗にする。手元で同じことをするのは`just text-links`
- ステージした変更で増えた http(s) の URL が切れていないかの検査（`check new URLs`ジョブ。[textgraph](../../tools/textgraph/README.md)の`urls --staged`）。文書（`.md`・`.mdc`・`.txt`・`.rst`）をステージしたコミットだけで走り、見るのはコミット元のリポジトリに新しく増えた URL だけ。コミットを止めるのは、切れと決まったとき（404・410、名前解決できないホスト、リポジトリ自身に無いパス）だけ。オフライン・時間切れ（20 秒）・401・403・429・5xx などで確かめられなかったときと、textgraph が動かなかったときは警告だけにし、committing のラッパーが成功の報告の`WARNINGS`に出す。相手のサイトの都合で無関係な PR が落ちないよう CI には入れない（[ci-policy](./ci-policy.md)）。後から切れた URL は`just text-urls`で調べる（全文書なので数分かかる）
- テンプレートの版の上げ忘れの検査（`templates`のコミットだけ。導入先に届くファイルを変えたのに`template.toml`の`version`が`HEAD`より上がっていなければブロックし、自動では上げない）。ファイルの削除だけのコミットも見るため、`glob`ではなく`only: run`で`templates`に絞る。規則は[templates/core/VERSIONING.md](../../templates/core/VERSIONING.md)。形式の検査とテストはCI（`umbrella-check.yml`）でも走る
- ステージ済みMarkdownのPrettier整形、ステージ済みPythonの`ruff format`整形、ステージ済みファイルのsecretlint
- Windowsでは`{staged_files}`の展開がCreateProcessのコマンドライン長制限に当たることがある。マニフェスト自動バンプとsecretlintはgitのステージ済み一覧をスクリプト側で読む（secretlintは分割実行）

`pre-commit`は`piped`で preflight → fix → uv lock → format → check → URL の検査の6段に分け（uv lock はアンブレラだけ）、各段の中は`parallel`で並列実行する（fixerの書き込みとPrettier/ruffが同じファイルを奪い合わないため）。`maintenance/scripts`のPythonタスク群は段ごとに1ジョブ（`maintenance/scripts/precommit`）へまとめ、プロセス内で依存順に実行する。ジョブごとの`powershell`+`uv run`起動コストを避けるためで、新しい決定論的Pythonタスクはlefthookジョブを増やすのではなく`maintenance/scripts/precommit/__main__.py`へ足す。例外は URL の検査で、`check`の後の単独の段にしている。外へ URL を送るので、トークンを含む URL を送らないよう secretlint が通ってから動かすためと、`LEFTHOOK_EXCLUDE`でこれだけを外せるようにするため。preflight（`precommit preflight`）は fix 段が書く内容を計画して検査だけを行い、失敗すると並列の fix ジョブがどれも走らない（`precommit fix`も最初に同じ検査をする）。

## サブモジュールでのコミット

アンブレラのフックは、サブモジュールの中のコミットでは発火しない。各サブモジュールの`lefthook.yml`は`extends: [../maintenance/lefthook/submodule.yml]`だけを持ち、同じ preflight → fix → format → check → URL の検査を走らせる（`just sub-hooks-install`で入れる。単体で clone したときは`extends`先が無いので黙って何も走らない）。手順は[repo-layout](./repo-layout.md#コミットは-2-段階)。

### コミット元の境界

`maintenance/scripts`のタスクは、justが`--origin`で渡すコミット元のリポジトリ（アンブレラか、チェックアウト済みのサブモジュール）だけを読み書きする（[`repo_git.py`](../scripts/repo_git.py)）。ほかのリポジトリにステージ済みの変更があっても、版上げ・`SKILL.md`の補完・secretlint・バンプチェックの対象にならない。例外は`local-configs-check`で、全リポジトリの index の不変条件を見る。`text-links-check`は、コミット元の文書のリンク先としてだけ、ほかのリポジトリ（アンブレラでは gitlink のコミット）のファイル一覧を読む。アンブレラ側の移動でサブモジュールの文書が切れたときはコミットでは止まらず、CI が見つける。`model-refs-check`はコミット元のステージ済みファイルのパスを読むが、中身は作業ツリーから読む。`--all`（CI・手動の再生成）は従来どおり全体を対象にする。

- **サブモジュールのコミット**: アンブレラに書かない。アンブレラの集約生成物は、ポインタ更新のコミットで作る。フックから起動する`uv run`はすべて`--frozen`で、`uv.lock`を書き換えない。フックに`uv run`を足すときも付ける。
- **アンブレラのコミット**: 集約生成は、読むサブモジュール（`skills`・`tools`・`agent-compat`・`workflow`）が、アンブレラの index の gitlink と同じ`HEAD`にあり、未コミットの変更と未追跡ファイルが無いときだけ走る。満たさなければ preflight で止まる。サブモジュール直下の`plans/`の中だけの差は、生成処理が読まないので無視する（コミット済みでポインタが遅れている場合も、未コミットの場合も）。ポインタのコミットが手元に無いなど、差を調べられないときは止まる。
- **`uv.lock`**: アンブレラのコミットの`uv lock`ジョブ（`precommit lock`、[`sync_uv_lock.py`](../scripts/release/sync_uv_lock.py)）が作ってステージする。ワークスペースのメンバーを持つサブモジュール（`pyproject.toml`の`members`から求める。`skills`・`tools`・`agent-compat`・`workflow`・`mcps`）の gitlink か、ルートの`pyproject.toml`がステージされたときに走り、`uv lock --check`が失敗したときだけ`uv lock`を流す。手の`uv run`が書き換えて未ステージで残った`uv.lock`も、このときに正しい内容にしてステージする（`uv.lock`の一部だけをステージしていれば、lefthook が残りを退避してから走り、コミット後に未ステージのまま戻す）。走る前に、これらのサブモジュール全部が checkout 済みで上と同じ鮮度を満たすことを preflight が確かめる（ルートの`pyproject.toml`だけのコミットでも掛かる）。並列の fix ジョブと`index.lock`を取り合わないよう、fix の後の独立したジョブにしている。
- **`CATALOG.md`**: それを持つリポジトリのコミットで、生成結果が index と違えば書き換えて、タスク自身がステージする（lefthook の`stage_fixed`は、もともとステージ済みのファイルしか`git add`し直さない）。`skills`だけでなく`tools`・`agent-compat`・`workflow`でも同じコミットに入る。生成に使うのはコミットされる内容だけで、未ステージの`SKILL.md`の変更や未追跡のスキルは入らない。`CATALOG.md`に手で直した未ステージの変更があれば preflight で止まる（`just skills-catalog-md`の出力が未ステージで残っているだけなら止まらない）。

### 止まったときの対処

| メッセージ                                                  | 原因と対処                                                                                                                                                                                                                                                                                                                                                                             |
| ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `has unstaged changes`                                      | 版上げが要るマニフェストに、ステージしていない変更がある。その変更をステージするか退避して再コミットする。フックは何も書いていない                                                                                                                                                                                                                                                     |
| `CATALOG.md must be regenerated`                            | 再生成が要る`CATALOG.md`に、手で直した未ステージの変更がある。生成物なので`git restore <path>`で捨てて再コミットする。フックは何も書いていない                                                                                                                                                                                                                                         |
| `path-limited commit`                                       | `git commit -- <path>`で版上げ・`SKILL.md`の補完・`CATALOG.md`の再生成・`uv.lock`の更新が要る。対象をステージして、パスを付けずにコミットする                                                                                                                                                                                                                                          |
| `<sub>: HEAD is not the gitlink staged`                     | アンブレラのコミットで、サブモジュールのコミットがまだ gitlink に入っていない。`git add <sub>`してから再コミットする                                                                                                                                                                                                                                                                   |
| `<sub>: has uncommitted or untracked changes`               | 集約生成が読むサブモジュールに未コミットの変更がある。サブモジュールでコミットするか退避する                                                                                                                                                                                                                                                                                           |
| `<sub>: not checked out`                                    | ワークスペースのメンバーを持つサブモジュールが未 checkout で、`uv lock`がそのメンバーを落としてしまう。`just sub-init`してから再コミットする                                                                                                                                                                                                                                           |
| `uv lock failed`                                            | ネットワーク不通や依存の解決の失敗。`uv.lock`は元に戻してある。原因を直して`uv lock`と`git add uv.lock`をしてから再コミットする                                                                                                                                                                                                                                                        |
| `Failed to save unstaged changes`（lefthook）               | ステージした gitlink のサブモジュールに、未コミットの変更・未追跡ファイルがあるか、`HEAD`が gitlink と違う。lefthook がジョブの前に止める。サブモジュールでコミットするか退避し、`HEAD`が違えば`git add <sub>`する。committing のラッパーは`git commit`の前に`コミットに入るサブモジュールが汚れている`と対象を挙げて止める（パス指定のコミットは判定せず lefthook に任せる）          |
| `unstaged or untracked index inputs`（skills plugin index） | `README.md`・`plugins/`の下に未ステージか未追跡のファイルがある。`git status`を見てステージするか退避し、再コミットする                                                                                                                                                                                                                                                                |
| `this commit breaks N link(s)`                              | ステージした変更でリンクが切れた。直前に`文書:行: リンク -> 理由`が並ぶ。文書を直してステージする。`untracked`はリンク先の`git add`し忘れ、`stale-pointer`は`git add <sub>`のし忘れ。サブモジュールの中の移動でアンブレラの文書が切れたときは、ポインタ更新と同じコミットで文書を直す。わざと架空にしたリンクは、バッククォートで囲むか`.textgraph.toml`の`ignore_targets`に足す       |
| `this commit adds N dead URL(s)`                            | ステージした変更で増えた URL が切れている。直前に`文書:行: URL -> 理由`が並ぶ。後継の URL に直すか消して、ステージする。わざと書いた架空の URL や、private なので常に 404 になる URL は、バッククォートで囲むか`.textgraph.toml`の`ignore_urls`に足す。相手のサイトの一時的な不調だと確かめたときだけ、`LEFTHOOK_EXCLUDE="check new URLs"`を付けて、この検査だけを外してコミットできる |

fix 段まで成功して check 段で止まったときは、fix 段が書いてステージした内容（版上げなど）が index に残る。原因を直して再コミットすれば、版上げは二重にならない（index の版数が`HEAD`と違うため）。

各ジョブは`glob`で対象を絞り、関係するファイルがステージされたときだけ走る。多くは`stage_fixed: true`のため、再生成・整形後の内容は通常同じコミットへ自動で再ステージされる。成功後に生成物または整形結果が残留した場合は、残留ファイルをステージしてフック付きの追加コミットに含める。追加コミットを省略して作業ツリーへ残さない。

### フックを変えたときの確認

`lefthook.yml`・`maintenance/lefthook/submodule.yml`・フックから呼ぶスクリプト・committing のラッパーを変えたら、[`real_hooks.py`](../scripts/tests/real_hooks.py)で本物の設定のままコミットを流して確かめる。リポジトリ外の作業場所にアンブレラと全サブモジュールを clone し、未コミットの`lefthook.yml`・`maintenance/`の変更を上書きしてから、境界のケースを 1 つずつ`git commit`する。全ケースで 6〜10 分ほどかかるので CI では流さず、CI の境界は、削った設定で流す`test_precommit_boundary.py`が受け持つ。

```sh
uv run --frozen python maintenance/scripts/tests/real_hooks.py <リポジトリ外の絶対パス> --setup  # 全ケース
uv run --frozen python maintenance/scripts/tests/real_hooks.py <同じパス> pointer_uv_lock       # 個別（--setup を付けなければ clone を使い回す）
```

- フックを直したら`--setup`で clone を作り直す。付けないと前の内容のまま流れる。
- サブモジュールの変更は上書きされない。サブモジュールでコミットし、アンブレラのポインタもコミットしてから流す。
- Windows では`C:/rh`のような短い作業場所を使う（長いと clone が`Filename too long`で落ちる）。
- `pnpm install --offline`を使うので、その OS で一度`pnpm install`を済ませておく。`uv lock`が走るケースはネットワークが要ることがある。
- Windows では、並列のフックの`uv run`が`.venv`のファイルを取り合い、ロックのエラーでコミットが失敗することがある（`commit_all`で、単独で流しても 3 回に 1 回ほど起きた。版上げが起きる`git commit -a`で出やすい）。そのケースだけを流し直し、成功すればフックの不具合とは扱わない。

## 「手で実行して」ではなく「フックに任せる」

新しいチェック・再生成ステップを追加するときは、`glob`で対象を絞れる形にできないか先に検討し、できるならlefthookジョブとして実装する。スキルの本文には、lefthookが**既にやっていること**（何が走るか、失敗時の直し方）を書けばよく、同じコマンドを手で実行するよう指示する記述は避ける。判断が要る列挙（`skill-tool-impact`）はこの対象外で、lefthookに無いので[committing](../plugin/skills/committing/SKILL.md)がコミット前に叩かせる。

エージェントがコミットするときは生の`git commit`を叩かない。[committing](../plugin/skills/committing/SKILL.md)の同梱ラッパー（`maintenance/plugin/skills/committing/scripts/commit.py`）が同じフックを走らせ、成功/失敗ジョブと直し方だけを返す。lefthookの実行ログをコンテキストに流さないためであり、衛生処理そのものをフックの外へ出す変更ではない。

## 例外: 有料/外部AI API呼び出しはフック化しない

`skill_meta_field_fill.py`（[skill-meta-fields](./skill-meta-fields.md)、内部でaimを呼びOpenRouter APIを叩く）は、意図的にlefthookへ組み込まれていない。コミットのたびに課金を伴うAI呼び出しが走らないよう、明示呼び出し専用（該当スキルの`disable-model-invocation: true`）に留める。「自動化を最大限に活用する」の対象は、決定論的で無料/低コストな整形・再生成に限る。

## 新しいフォーマッタ/リンタを足す場合

設定はルートの`pyproject.toml`（Python/ruff）や`.prettierrc.json`（Markdown等）のような一箇所にまとめ（ツールごとの個別コピーを作らない）、lefthookに正しい`glob`を持つジョブを1つ追加する。

## 新しい「生成物ペア」（SSOT→生成スクリプト）を足す場合

既存の`ai-tools.yaml`由来ジョブと同じ形で、SSOTファイルと生成トリガーになりうるファイルの両方を`glob`に含めたlefthookジョブを追加する。この設計思想自体は[repo-ssot-pattern](./repo-ssot-pattern.md)参照。

## 関連

- [ai-tools-config](./ai-tools-config.md) — 生成される個々のファイルと生成スクリプトの詳細
- [skill-md-commits](./skill-md-commits.md) — `SKILL.md`をコミットする際にlefthookが実行する内容と、詰まったときの直し方
- [repo-ssot-pattern](./repo-ssot-pattern.md) — SSOT→生成スクリプト→lefthookという一連の設計パターン
- [committing](../plugin/skills/committing/SKILL.md) — エージェント向けコミット手順（lefthook出力を要約するラッパー付き）

## このドキュメントの位置づけ

`maintenance/plugin/`はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。既存方針に従い、この内容を`ai-tools.yaml`へ登録しないこと。詳細は[ai-tools-config](./ai-tools-config.md)参照。
