---
type: Plan
status: implementing-in-progress
steps: # 上から実行順。1 キー = 1 コミット以上
  slash-invocation: done
  nested-claude: done
  add-dir-wording: done
  verify-and-record: done
  wrap-up: paused
---

# skill-dogfooding 自体の不具合修正 実装プラン

経緯は[ラフプラン](skill-dogfooding-fixes/rough/01-initial-idea.md)。対策の候補のうち何を採るかは、本プランの「決定事項」が正。

## やること

スキルのドッグフーディング周回（`skill-dogfooding`）で見つかった不具合 3 件を直す。

1. `slash-invocation` — スラッシュコマンドで起動したスキルを `NOT INVOKED` と出さない。
2. `nested-claude` — 対象スキルが内側で `claude` を実行するのを既定で拒否し、必要なシナリオだけ明示的に許可できるようにする。
3. `add-dir-wording` — `SKILL.md` の `--add-dir` の例から端末固有のパスをなくす。
4. `verify-and-record` — `claude-cli-use` を対象に実際に走らせて 1・2 を確かめ、台帳に記録する。

対象外: `claude-cli-use` など対象スキル側の変更、`claude` 以外の拒否リストの見直し（「報告事項」を参照）。

## 読むべきファイル・実行推奨Grep

**直す箇所を確認するため（優先度: 高）**

- 読む: `maintenance/plugin/skills/skill-dogfooding/scripts/run_dogfood.py` — 冒頭の docstring（安全モデル）、`EXTERNAL_WRITE_DENY`、`build_command`、`summarize`、`print_report`、`main` の引数
- 読む: `maintenance/plugin/skills/skill-dogfooding/SKILL.md` — 「2. シナリオを作る」「3. ドッグフーディング」「結果の読み方」の表、「やらないこと」

**テストの置き方を合わせるため（優先度: 中）**

- 読む: `maintenance/scripts/tests/test_upstream_docs_sync.py` の冒頭 — `maintenance/plugin/` のスクリプトを `sys.path` に足して import する書き方

**説明と記録を合わせるため（優先度: 中）**

- 読む: `maintenance/docs/skill-risk-maintenance.md` の「ドッグフーディングの方法」
- 読む: `maintenance/plugin/skills/skill-dogfooding/scripts/record_dogfood.py` の引数
- 読む: `skills/plugins/cc-knowledge/skills/claude-cli-use/SKILL.md` — 検証シナリオの対象
- Grep: `run_dogfood` — ほかに使い方を書いた場所が増えていないか

## 触るファイル

- 変更: `maintenance/plugin/skills/skill-dogfooding/scripts/run_dogfood.py` — 起動判定、入れ子 `claude` の拒否と許可フラグ、警告
- 変更: `maintenance/plugin/skills/skill-dogfooding/SKILL.md` — 上記の使い方、`--add-dir` の例、`meta.version`
- 新規: `maintenance/scripts/tests/test_run_dogfood.py` — `summarize` と `build_command` のテスト（`claude` は起動しない）
- 変更: `maintenance/docs/skill-risk-maintenance.md` — 安全モデルと起動判定の説明
- 変更: `maintenance/skill-risk/dogfood.yaml` — `record_dogfood.py` で書く（手で編集しない）

すべてアンブレラのファイルで、サブモジュールのコミットは要らない。

## 確認済みの挙動

2026-12-26 に Claude Code 2.1.354（macOS、haiku）で、使い捨てのプラグインを使い `run_dogfood.py` と同じ隔離オプションで確かめた。

| 確かめたこと                                                                                              | 結果                                                                                                                                                                      |
| --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `/plugin:skill <引数>` で起動したときの stream-json                                                       | スキルは本文どおり動くが、stream には `Skill` の `tool_use` も最初のユーザーメッセージも出ない                                                                            |
| `init` イベントの `slash_commands`                                                                        | `disable-model-invocation: true` のスキルも `plugin:skill` の形で載る                                                                                                     |
| 接頭辞なしの `/skill` で起動する                                                                          | プラグインのスキルに解決されて動く                                                                                                                                        |
| 存在しない `/plugin:nosuch` を渡す                                                                        | エラーにならず、`result: success` で普通の依頼として答える                                                                                                                |
| スキルの `allowed-tools: Bash(claude *)` だけがあり、拒否が無い                                           | `claude --model haiku --dangerously-skip-permissions ...` も含めて通る（不具合 2 の再現）                                                                                 |
| `--disallowedTools "Bash(claude:*)"`（`--allowedTools` に `Bash` 全体を渡した状態）                       | `claude ...`、`env X=1 claude`、`X=1 claude`、`cd . && claude`、絶対パス、`timeout 5 claude` を拒否する。`bash -c 'claude ...'` は通る                                    |
| `--disallowedTools "Bash(claude *dangerously-skip-permissions*)"` と `"Bash(claude *bypassPermissions*)"` | オプションの位置や前置き（`env X=1`、`cd . &&`）に関係なく、その語を含む `claude` だけを拒否し、ほかの `claude` は通す。`--allow-dangerously-skip-permissions` も拒否する |

`PowerShell(...)` のルールは、この端末では確かめていない。

## 決定事項

| 決定                                                                                                                                                                                                                                               | 理由                                                                                                                                                                                               |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| スラッシュ起動は、渡した依頼文の先頭の `/<名前>` が期待するスキルで、かつ `init` の `slash_commands` に載っているときに `INVOKED (slash command)` とする                                                                                           | ラフプランの「transcript の最初のユーザーメッセージを見る」は、stream に出ないので使えない。依頼文だけで判定すると、名前を間違えたときも起動したことになる                                         |
| `--expect-skill` は今と同じく `plugin:skill` と `skill` のどちらでも受ける。依頼文側も両方の形を受け、接頭辞なしのときは `slash_commands` に `<対象プラグイン>:<名前>` があるかを見る                                                              | 接頭辞なしの `/skill` でも起動することを確認済み。どちらかの形だけにすると `NOT INVOKED` の誤報が残る                                                                                              |
| `--json` の `expected_skill_invoked` は真偽値のまま残し、起動の経路（Skill ツール / スラッシュ）は別のキーで足す                                                                                                                                   | 今の出力の意味を変えない                                                                                                                                                                           |
| `claude` の実行は既定で全部拒否する（`Bash(claude:*)` と `PowerShell(claude:*)`）                                                                                                                                                                  | 外側の拒否リストも `--max-budget-usd` も内側の `claude` には効かない。内側は利用者の設定で動くので、外部に書き込める可能性もある。`allowed-tools` を持つスキルでも拒否が優先される                 |
| 入れ子の実行が要るシナリオのために `--allow-nested-claude` を足す。全面拒否の代わりに、`dangerously-skip-permissions` か `bypassPermissions` を含む `claude` だけを、`Bash` と `PowerShell` の両方で拒否する                                       | 全面拒否だけでは `claude-cli-use` の中心の手順を試せない。この 2 語の拒否は語順に依存しないことを確認済み。`claude-cli-use` は `PowerShell(claude *)` も許可している                               |
| `--allow-nested-claude` は拒否を緩めるだけで、`claude` を許可リストには足さない。スキルの `allowed-tools` に無ければ `--allow` も渡す                                                                                                              | 「実行するコマンドは `--allow` で渡す」という今の決まりを例外なく保つ                                                                                                                              |
| 実行された内側の `claude` のうち `-p`／`--print` を含むもの（語順は問わない）について、`--max-budget-usd` が無い、`--tools` が無い、`--tools` の値が読み取り専用（`Read`・`Grep`・`Glob`）に収まらない、のどれかなら要約に警告を出す。止めはしない | 「付いていないこと」や値の範囲は拒否パターンで書けない。スキル側の不具合の候補でもあるので、見えるほうが役に立つ。`claude --version` などは費用がかからないので対象外                              |
| `--allow-nested-claude` を使う依頼文には、内側に `--max-budget-usd`・`--tools Read,Grep,Glob`・`--permission-mode plan`・`--strict-mcp-config` を付けるよう書く、と `SKILL.md` で必須にする                                                        | 警告は実行後にしか出ないので、費用と書き込みは依頼文で抑える。`--tools` は組み込みツールしか絞らないので、MCP は別に切り離す                                                                       |
| `--add-dir` の例は「アンブレラのルート（ルートで `git rev-parse --show-toplevel` を実行した出力）」と書く                                                                                                                                          | 端末に依存しない。サブモジュールの中で実行するとサブモジュールのルートが返るので、実行場所も書く                                                                                                   |
| `skill-dogfooding` 自身を台帳に `fixed` で記録する。`claude-cli-use` の行は変えない                                                                                                                                                                | `maintenance/plugin/` はランキングの対象で、`skill-dogfooding` も載っている（2026-12-26 時点で点数 41）。不具合は実際の周回で見つかり、検証も実際のシナリオで行う。`claude-cli-use` は直していない |

## 注意点・落とし穴

- `bash -c 'claude ...'` のように別のシェルに包んだ実行は拒否できない。通るのは `bash` や `Bash` 全体を許可したときだけなので、対策は足さず、`SKILL.md` に「`--allow "Bash"` や `Bash(bash:*)` のような広い許可を渡さない」と書く。スクリプトの中から `claude` を呼ぶスキル（`claude-cli-docs` の help 取得など）も同じ理由で止まらない。
- 警告は、要約用に短くしたコマンドではなく元のコマンドで判定する。今の `bash` の一覧は 200 文字で切っているので、長い依頼文の後ろにあるオプションを見落とす。
- 拒否された呼び出しには警告を出さない。`permission_denials` の `tool_use_id` と `tool_use` の id で照合する（同じコマンドの再実行を取り違えないため）。今の `summarize` は id を残していない。
- 内側の `claude` は利用者の設定で動くので、`--tools` で絞っても利用者のフックは走る。残るリスクとして `SKILL.md` に書く。
- 警告は単純な文字列の検査なので、依頼文の中に `--tools` などの語があると見逃す。厳密な構文解析はしない。
- 権限を外す指定の拒否は、依頼文の中にその語があるだけの `claude` も止める。誤って止まるぶんには安全なので許容する。
- 入れ子を拒否すると、`claude mcp --help` のような無害なコマンドも `permission denials` に出る。スキルの不具合と読み違えないよう「結果の読み方」の表に書く。
- 依頼文の末尾に足す報告の指示は、スラッシュ起動ではスキルの `$ARGUMENTS` に入る。判定には先頭の語だけを使う。
- 依頼文は `--prompt` と `--prompt-file` の両方から来る。どちらでも同じ判定にする。
- `SKILL.md` を変えるコミットごとに `meta.version` を上げる。上げないと pre-commit が拒否する。

## 検証

- 各実装キー: `uv run --frozen pytest tests/test_run_dogfood.py`（`maintenance/scripts` で実行）。テストで押さえる観点は次のとおり。
  - 起動判定: Skill ツール経由、スラッシュ起動（接頭辞あり・なし）、`slash_commands` に無い名前、別スキルのスラッシュ起動、期待値の 2 通りの書き方
  - 起動コマンド: 既定で `claude` の全面拒否が `Bash`・`PowerShell` の両方に入る。フラグを付けると両方とも部分拒否に替わり、既存の拒否は残る
  - 警告: 指定が揃った場合、片方だけの場合、広い `--tools`（`default`、`Bash` など）、`--model haiku -p` や `cd x && claude -p` の語順、`claude --version`、200 文字を超えるコマンド、拒否された呼び出し
- テストは CI の `workspace-tests` ジョブが `maintenance/scripts` ごと走らせるので、workflow の変更は要らない。
- `verify-and-record`: 次の 3 件を `--model haiku` で走らせる。並列でよい（作業ディレクトリは分ける）。
  1. `claude-cli-use` をスラッシュ起動、フラグ無し — `INVOKED (slash command)` と出て、内側の `claude` が `permission denials` に出る
  2. `claude-cli-use` をスラッシュ起動、`--allow-nested-claude` あり — 内側の `claude -p` が実行され、決めた指定が付いていれば警告が出ない
  3. 自動起動できる参照型スキル（`topics` の `linear-docs` など）にスキル名を出さない依頼 — 今までどおり `INVOKED` と出る
- どれも、終わったあとに `git status` で対象リポジトリが変わっていないことを確かめる。
- 期待どおりにならなければ、該当するキーに戻って直してから記録する。

## ルール更新ポイント

- `maintenance/docs/skill-risk-maintenance.md`（追記）: 「ドッグフーディングの方法」に、入れ子の `claude` を既定で拒否する理由と `--allow-nested-claude` を `nested-claude` のコミットで、スラッシュ起動の判定方法を `slash-invocation` のコミットで足す。
- `run_dogfood.py` 冒頭の docstring の安全モデルも `nested-claude` で更新する。削除済みの `plans/skill-risk-dogfooding` への参照は、`skill-risk-maintenance.md` への参照に替える。
- `SKILL.md` に足すのは次の内容。
  - `slash-invocation`: `disable-model-invocation: true` のスキルには「スキル名を出さない依頼」を作らず `/plugin:skill <依頼>` で起動すること。「結果の読み方」の表に `INVOKED (slash command)` の意味（自動起動は確かめていない）と、スラッシュの名前を間違えても `NOT INVOKED` になること
  - `nested-claude`: `--allow-nested-claude` を使う条件と依頼文に書くこと、残るリスク、`Bash` 全体や `Bash(bash:*)` を `--allow` に渡さないこと。表に、既定で拒否された `claude` と新しい警告の読み方
- 新しいルールファイルは作らない。

## 進め方

- **実行主体**: メインエージェント単独。触るのがほぼ同じ 2 ファイルなので、分担すると衝突する。
- `slash-invocation`・`nested-claude`・`add-dir-wording` は互いに独立で、どこで止めても動く。スクリプト・テスト・説明は同じコミットに入れる。
- 台帳の `--fix` にはコミット済みのハッシュが要るので、`verify-and-record` は実装のコミットが済んでから行う。`--fix` には `nested-claude` のコミットを、`--note` には 3 件の要点を 1 行で書く。

## 計画との差分

- `verify-and-record` で、`permission denials` が 0 件と出る既存の不具合が見つかり、`run_dogfood.py` で直した。バックグラウンドのサブエージェントが動くと `result` イベントが複数出て、最後の 1 件の拒否しか見ていなかった。拒否された呼び出しの警告を除く判定にも響く。
- シナリオ 2 は 1 回目に `claude ...; echo "EXIT=$?"` の `echo` が許可されておらず拒否されたので、`--allow "Bash(echo:*)"` を足して走らせ直した。

## 報告事項

- [x] `EXTERNAL_WRITE_DENY` の既存の項目は `Bash(...)` だけで、`PowerShell(git push:*)` などが無い。Windows で `PowerShell(...)` を広く許可すると、外部への書き込みを止められない可能性がある（プラン作成時） → 別のプランへ: [windows-tests-and-vault-sample](windows-tests-and-vault-sample.md) の `dogfood-powershell-deny`
- [x] `PowerShell(claude ...)` の拒否（全面・部分とも）は macOS では確かめられない。Windows 端末での確認が要る（プラン作成時） → 別のプランへ: 同上
- [x] `linear-docs` の `SKILL.md` は保存先を `output/temp/<slug>.txt` と書くが、`docs/use-cycles` の実際の名前は `docs__use-cycles.txt` だった（verify-and-record） → 報告のみ

## 完了記録

- **完了範囲**: 不具合 3 件の修正（`6b1faa0`・`752bd60`・`b93b1b9`）と、検証中に見つかった拒否の取りこぼしの修正。台帳に `skill-dogfooding` を `fixed` で記録した。
- **検証結果**: `test_run_dogfood.py` は 58 件すべて通過。実機（Claude Code 2.1.354、macOS、haiku）では、(1) フラグ無しのスラッシュ起動は `INVOKED (slash command)` で、内側の `claude` を拒否した（直した集計は、保存した stream を読み直して確かめた）。(2) `--allow-nested-claude` では内側の `claude -p` が決めた指定付きで実行され、警告は 0 件。(3) `linear-docs` はスキル名を出さない依頼で `INVOKED`。シナリオ 3 が更新した `linear-docs/output/llms.txt` は元に戻した。
- **計画との差分**: 上の「計画との差分」のとおり。
