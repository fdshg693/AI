---
type: Plan
status: implementing-in-progress
steps:
  01-index-free-core: done
  02-diff-scope: done
  03-anchors-fix-impact: done
  04-skill-and-docs: done
  05-dogfood: in-progress
  99-wrap-up: todo
---

# textgraph を日常のコーディング作業向けに作り直す 実装プラン - 概要

## 要件

- 準備なしで `textgraph check` を打てば、リンク切れが分かる。
- 対象を「コミット前の変更」「ステージ済み」「ブランチの差分」「2 つのコミットの間」に絞れる。
- 絞ったときに出るのは、**その変更で新しく生じた切れ**。変更したファイルの中だけでなく、消した・動かしたファイルを指している、触っていないファイルのリンクも出る。
- 変更したファイルを指している文書（直し忘れの候補）が分かる。
- このリポジトリのコミットと CI で自動で走り、エージェントにもスキルが見える。
- スキルは 1 個のまま。

### 現状の問題（2026-12-24 に確認）

| 事実                                                                                                                    | 意味                                                                     |
| ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 索引がある 7 リポジトリの最終 sync は、すべて 2026-11-15。`check` は全部「index is stale」で終わる                      | `init`/`sync` の手間で、実際には使われていない                           |
| 索引を使わず全文書をメモリ上で走査しても、どのリポジトリも 1 秒以内（最大の `skills` で 309 ファイル・0.9 秒）          | この規模では索引が要らない                                               |
| 比較は `--baseline` だけで、変更の前に JSON を保存しておく必要がある                                                    | 変更した後に思い立っても使えない。Git は変更前の状態を持っている         |
| 索引の外のリンク（アンブレラからサブモジュールの中など。アンブレラでは 867 件中 166 件）は、件数しか出ない              | サブモジュールの中の移動でアンブレラの文書が切れても、差分として見えない |
| 見出しへのリンク（`file.md#見出し`）は検査しない。試作では本物の切れが 2 件見つかり、誤検出は無かった                   | 日常で起きる切れを見落としている                                         |
| 削除・移動を含む直近のコミットを再生すると、`workflow` で 4 コミットが計 16 件の切れを残していた                        | 差分の検査があれば防げた。検証の実例に使う                               |
| スキルが `skill-tools.example.yaml` の `install_skills` に無く、フックにも CI にも繋がっていない                        | エージェントが存在を知る機会が無い                                       |
| 全リポジトリの今の切れは 7 件だけで、すべてサンプルや雛形の意図的な架空リンク                                           | 最初から「切れがあれば失敗」にできる                                     |
| 追跡ファイルだけの新しい clone では、手元で見えない切れがさらに 14 件ある。gitignore 済みの生成物や Junction を指すもの | ディスクの有無だけで判定すると、手元では通って CI で落ちる               |

### 対象外

- http(s) の URL の生存確認（遅く、結果が揺れる）
- YAML / JSON のパス、コードの import
- `templates/` の各 lint が持つリンク検査の置き換え（テンプレートは単独で動く必要がある）
- 常駐・ファイル監視・MCP

## 出来上がりの使い方

```text
textgraph check                      # 全文書
textgraph check docs/ README.md      # リンク元を絞る
textgraph check --changed            # HEAD から作業ツリーまで（未追跡を含む）
textgraph check --staged             # これからコミットする内容
textgraph check --diff main...       # ブランチで増えた切れ（main との分岐点から作業ツリーまで）
textgraph check --diff A..B          # 2 つのコミットの間
textgraph impact docs/guide.md       # これを指している文書
textgraph impact --changed           # 変更したファイルを指している、まだ直していない文書
textgraph fix --changed [--apply]    # 移動で切れたリンクを直す
```

`--recurse-submodules` を付けると、チェックアウト済みのサブモジュールもまとめて見る。

## 実装ステップ

1. [01-index-free-core.md](01-index-free-core.md) — 索引を無くし、1 コマンドで動くようにする
2. [02-diff-scope.md](02-diff-scope.md) — 差分への絞り込みと「新しく生じた切れ」の判定
3. [03-anchors-fix-impact.md](03-anchors-fix-impact.md) — 見出しリンク、移動に強い `fix`、差分の `impact`
4. [04-skill-and-docs.md](04-skill-and-docs.md) — スキルと文書を場面別に書き直す
5. [05-dogfood.md](05-dogfood.md) — pre-commit・CI・エージェントに繋ぐ

1 → 2 → 3 → 4 → 5 の順。急ぐなら 3 を後に回し、2 → 4 → 5 と進めてもよい（要望の中心は 2 まで）。その場合は次の 3 点に注意する。

- Step 4 では Step 3 の機能を書かず、Step 3 を行うときに `SKILL.md`・`docs/integrations/cli-tools.md` も更新する。
- 見出しの検査は既定で有効なので、入れた時点でフックと CI にも効く。先に既知の 2 件（Step 5）を直す。
- Step 1 で減る rename 候補は、Step 3 まで戻らない。

## 主要な決定事項

| 決定                                                                                                       | 理由                                                                                                                        |
| ---------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| ツールは分けず、`textgraph` 1 本を作り直す                                                                 | `check`・`impact`・`fix` は抽出・解決・差分の読み取りを共有する。分けると同じ土台が 2 つ要る。スキルも 1 個で済む           |
| 索引（SQLite）と `init`・`sync`・`status`・`files` を廃止する                                              | 1 秒以内で終わる処理のために、状態と stale 判定を持つ価値が無い。`files` は `git ls-files` で足りる                         |
| `check --baseline` を廃止し、`--changed`・`--diff` に置き換える                                            | 比較元は Git にある。保存し忘れが起きない                                                                                   |
| 差分を絞る指定は `--staged`・`--changed`・`--diff` の 3 つで、同時に使えない。3 つのコマンドで意味を揃える | 覚えることを減らす                                                                                                          |
| 差分の検査は、文書を全部走査してから「変更前には切れていなかったもの」だけを残す                           | 変更したファイルだけを見ると、消したファイルを指す他の文書の切れを見落とす。全部の走査が 1 秒以内なので、先に絞る必要も無い |
| 変更前からある切れは件数だけを stderr に出し、終了コードに数えない                                         | 自分の変更と関係ない切れでコミットを止めない                                                                                |
| 終了コードは今と同じ（0 = 問題なし、1 = 切れあり、2 = 実行できなかった）                                   | 互換を保つ。ただし Python は未捕捉の例外でも 1 を返すので、フックは終了コードだけで「切れ」と「故障」を分けない（Step 5）   |
| 版は 0.3.0 にする                                                                                          | 互換の無い変更だが 0.x。リポジトリ内にコマンドの出力を読む利用者はいない（2026-12-24 に grep で確認）                       |

## 変更/新規ファイル一覧

`tools/` などのサブモジュールは 2 段階コミット。詳細は各ステップ。

- `tools/textgraph/`: `textgraph/` の `cli.py`・`check.py`・`extract.py`・`scan.py`・`query.py`・`config.py`（変更）、`store.py`（削除）、`snapshot.py`・`scope.py`・`fix.py`・`anchors.py`・`moves.py`（新規）、`tests/`、`README.md`、`config.example.toml`、`pyproject.toml`
- `tools/_plugin/my-tools/skills/textgraph/`: `SKILL.md`、`README.md`
- `maintenance/scripts/`: `check/check_text_links.py`・`tests/test_check_text_links.py`（新規）、`precommit/__main__.py`、`justfile`、`AGENTS.md`、`reorg/check_links.py`（削除）
- `.github/workflows/umbrella-check.yml`、`skill-tools.example.yaml`、ルートの `justfile`
- `.textgraph.toml`: アンブレラ（変更）、`templates/`・`experiments/`（新規）
- 今ある見出しリンクの切れ: `maintenance/docs/repo-ssot-pattern.md`、`mcps/dynamic_prompt/TOOLS.md`、`docs/topics/browser-automation/delegation.md`、`skills/` の 4 ファイル（Step 5）
- `docs/integrations/cli-tools.md`、`maintenance/docs/lefthook-automation.md`、`maintenance/plugin/skills/` の `committing`・`exploring-this-repo`

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`: 検査の内容と、止まったときの直し方（Step 5）
- `maintenance/scripts/AGENTS.md`: 新しい検査スクリプトの説明（Step 5）
- `maintenance/plugin/skills/committing/SKILL.md`: 失敗時の対処の表に 1 行（Step 5）
- `SKILL.md` を変えるコミットでは、毎回 `meta.version` を上げる（上げないと `skill-version-bump-check` で止まる）
- ルートの `AGENTS.md` には足さない。フックが自動で走るので、常に読ませる必要が無い

## 進め方

- **実行主体**: メインエージェントが順に進める。Step 1〜3 は同じファイルを触るので並行させない。
- 着手前に `git -C tools switch windows`（端末の作業ブランチ）になっていることを確かめる。
