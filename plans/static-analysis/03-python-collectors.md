---
type: Plan Step
status: implementing-done
---

# Step 3: Python の追加 collector

> [00-overview.md](00-overview.md) の続き。採用ツールは [01-research-tools.md](01-research-tools.md) で確定済み。

## やること

Step1 で採用したツールを、Step2 の指摘形式を返す collector として足す。型検査は範囲外（Step1 で決定）。

- 関数単位の複雑度: lizard（`-Ecognitive --csv -f <一覧>`）。Python と TS/JS の両方を 1 回で扱い、閾値超えを指摘に、全関数の値を Step5 のスコア入力にする
- 未使用コード: vulture（Python API）
- 重複コード: jscpd（Python と TS/JS を 1 回で扱う。Step4 では扱わない）
- import 依存: grimp（パッケージ内の循環）

## 読むべきファイル・実行推奨Grep

**外から呼ばれるため「未使用」に見えるものを洗い出すため（優先度: 高）**

- Grep: 各 `pyproject.toml` の `[project.scripts]` — CLI のエントリポイント
- Grep: `@mcp.tool`・`@app.`・`@pytest.fixture`・`conftest.py` — デコレータで登録される関数
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/` のエントリ — フックとして外部から起動される関数
- 読む: `maintenance/scripts/precommit/__main__.py` の `FIX_TASKS`/`CHECK_TASKS` — 文字列や表で参照される `main()`

**依存の単位を決めるため（優先度: 中）**

- 読む: `pyproject.toml` の `[tool.uv.workspace] members` と `maintenance/docs/uv-workspace.md`
- 読む: `workflow/issue-to-pr` から `workflow/claude-docker` への path 依存 — メンバー外の依存の扱い

## 触るファイル

- 新規: `maintenance/scripts/analysis/collectors/lizard.py` — CSV（列: NLOC, CCN, token, PARAM, length, location, file, function, long_name, start, end, cognitive）を読む
- 新規: `maintenance/scripts/analysis/collectors/vulture.py` — `vulture.Vulture(ignore_names=..., ignore_decorators=...).scavenge(paths)` を in-process で呼ぶ
- 新規: `maintenance/scripts/analysis/collectors/jscpd.py` — `temp/static-analysis/` に絶対パスの `path` 配列を書いた設定を作り、`pnpm exec jscpd` に渡す
- 新規: `maintenance/scripts/analysis/collectors/imports.py` — grimp
- 新規: `maintenance/scripts/analysis/whitelist/`（vulture の whitelist。Python ファイルで、`ignore_names`・`ignore_decorators` で抑えきれないシンボルを列挙する）
- 新規: `maintenance/scripts/tests/test_analysis_collectors_*.py`
- 変更: `pyproject.toml`・`uv.lock` — Step2 で `analysis` group に入れていなければ lizard・vulture・grimp を追加
- 変更: ルートの `package.json`・`pnpm-lock.yaml` — `jscpd` を devDependencies に版固定で追加（`pnpm dlx` は使わない）

## 決定事項・注意点／落とし穴

- 未使用コードの検出は誤検知が多い前提で、信頼度 60 以上をレポートで「要確認」として出す。自動削除はしない
- vulture は全ファイルを 1 回で渡さないとファイルをまたいだ使用を数えられない。分割すると誤検知が増え、CLI に一覧を並べると Windows の argv 長制限に当たるので、Python API で呼ぶ（collector は `uv run --group analysis` の中で動く）
- vulture の初期設定（Step1 で 173 件 → 121 件）: `ignore_names=["do_*", "handle_*", "log_message", "pytest_*", "visit_*"]`、`ignore_decorators=["@mcp.tool", "@*.tool", "@pytest.fixture", "@app.*", "@*.command"]`。pytest のフィクスチャ引数（`clean_hook_env` など、信頼度 100 で出る）は whitelist で抑える
- whitelist はアンブレラ側に置き、サブモジュールの中にツール固有の設定ファイルを置かない（置くと 2 段階コミットが増え、サブモジュール単体の利用者に関係ない設定が混ざる）
- 重複検出は jscpd の min-tokens 100（Step1 で 220 clones、4 秒）。50 だと 705 clones で tests の雑音が 189 件になる。テストコード・`plans/references/`・`templates/` は除外し、スキル間の意図的なコピー（`skills/plugins/*/skills/*` の `fetch_doc_page.py`・`download_*` など、約 100 件）は別カテゴリ「意図的な複製の可能性」に分ける
- jscpd の設定ファイルの `path` は絶対パスで書く（相対パスは設定ファイルの場所から解かれてエラーになる）
- lizard は TS の関数名の約半数が `(anonymous)` になる。指摘は `path:start` で特定し、シンボル名は参考扱いにする。閾値の初期値は認知的複雑度 15（Python 342 件・TS は Step4 で確認）
- import 依存はパッケージ内の循環を指摘にする（Step1 で skill_tools 1 組・memo 13 組）。メンバー間の依存は 3 本（`issue-to-pr`→`claude-docker`、`my-agents`→`mslearn-cli`・`tav-cli`）しかなく循環は起きない。禁止方向（例: `tools/` → `workflow/`）は `maintenance/docs/repo-layout.md` の境界から起こし、確定しないものは入れない
- grimp はルートの `.venv` に入ったメンバーを import 名で `grimp.build_graph(<name>, cache_dir=None)` する。import 名は各メンバーの `pyproject.toml` から取る。`TYPE_CHECKING` の import は外す（`exclude_type_checking_imports=True`）。メンバー外の Python（スキルのスクリプト、`maintenance/scripts`）は対象外
- collector 1 つが失敗しても他を止めない。失敗はレポートに「実行できなかった collector」として残す（Step2 の入口が例外を捕まえて `collectors/<name>.json` の `error` に書くので、collector 側は失敗したら例外を投げるだけでよい）
- collector の足し方（Step2 で実装済み）: `collectors/<tool>.py` に解析関数を書き、`collectors/__init__.py` の `COLLECTORS` に `(root, targets, out_dir) -> list[Finding]` を登録する。ツールの import は登録関数の中で遅延させる（`analysis` group が無くても他の collector とテストが動くように）。対象の一覧は `targets.python`／`targets.ts`（アンブレラからの相対パス）と、`out_dir/targets-python.txt`・`targets-ts.txt`（cwd をアンブレラのルートにして読む）。指摘の `category` は `findings.CATEGORIES` から選ぶ
- テストは、ツールの出力をフィクスチャで与えて解析部分だけを試す。CI は `analysis` group を入れないので、ツールの実物を呼ぶテストは置かない（置くならツールが無いとき skip する）
- 重複検出は Step2 の除外一覧（`hooks/generated/` など）を必ず通す。通さないと結果が生成物の複製で埋まる

## ルール更新ポイント

- なし（規約は Step6 の `maintenance/docs/static-analysis.md` にまとめる）

## 進め方

- **実行主体**: メインエージェントが進める。誤検知の洗い出し（どのシンボルが外から呼ばれているか）はサブエージェントに Grep を委任してよい。
- **TODO化**: collector 1 つ = 1 項目（複雑度、未使用コード、重複、import 依存）。

## 実行中に判明した変更

- 2026-12-17（Step1）: 仮置きのツールを確定（lizard・vulture・jscpd・grimp）。関数単位の複雑度（lizard）と重複（jscpd）は TS/JS もこのステップで扱うことにし、触るファイル・決定事項を書き直した。
- 2026-12-17（Step2）: collector の登録方法と、失敗を入口が記録することを決定事項に足した。
- 2026-12-17（Step3 完了）: vulture の `ignore_names`・`ignore_decorators` に、フレームワーク・標準ライブラリが名前で呼ぶもの（pydantic の validator、`sqlite3` の属性、モジュールの `__getattr__` など）を足し、95 件 → 31 件にした。whitelist（`analysis/whitelist/`）は対象の除外パターンに足した。jscpd はカテゴリ `intentional-copy` を新設し、1 clone を両側の 2 件の指摘にした。grimp は名前空間パッケージ（memo）と `[build-system]` の無いメンバーの扱いを足した。lizard は全関数を `functions.json` に書く。詳細は [progress/03-implementation-notes.md](progress/03-implementation-notes.md)。
