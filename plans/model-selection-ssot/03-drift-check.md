---
type: Plan Step
status: implementing-done
---

# Step 3: SSOT と食い違うモデル参照の検査

## やること

`maintenance/scripts/check/check_model_refs.py` を作り、アンブレラとサブモジュールの追跡ファイルからモデル ID 風の文字列を拾って `registry/models.yaml` と突き合わせる。退役 ID はエラー、未登録 ID は警告、SSOT の `reviewed_at` が期限切れなら警告。just レシピ（`models-check`）と CI（`umbrella-check.yml` で全走査）に組み込む。pre-commit（staged ファイルの退役 ID だけ）への登録は退役 ID を潰した後に [model-refs-replacement](../model-refs-replacement/rough/01-initial-idea.md) で行う。

## 読むべきファイル

- 優先（同種の検査の型）: `maintenance/scripts/check/check_local_configs.py` とそのテスト（registry の読み方・出力形式・終了コード・サブモジュールの走査）、`maintenance/scripts/check/scan_staged_secrets.py`（staged だけを見る方法）
- 組み込み先: `maintenance/scripts/justfile`、ルートの `justfile`（`maintenance/scripts/justfile` への転送レシピの有無と書き方）、`maintenance/scripts/precommit/__main__.py`（`Task` の一覧。`local-configs-check` が例）、`.github/workflows/umbrella-check.yml`、`maintenance/docs/lefthook-automation.md`、`maintenance/docs/justfile-conventions.md`
- 実行推奨 Grep（正規表現の当たりを確認する。下の例は Anthropic・OpenAI・Google だけで、cline-pass・cursor・Copilot のドット区切りは拾えない）: `git grep --recurse-submodules -nE "claude-(opus|sonnet|haiku|fable)-[0-9]|gpt-[0-9]|gemini-[0-9]|o[34]-mini" -- ':!**/output/**' ':!**/*.lock*'`

## 触るファイル

- 新規 `maintenance/scripts/check/check_model_refs.py`・同テスト（`maintenance/scripts/tests/` か既存のテスト配置に合わせる）
- 変更 `maintenance/scripts/justfile` — `models-check`（全走査）
- 変更 ルートの `justfile` — `models-check` の転送レシピ（AGENTS.md に書く `just models-check` がルートで動くように）
- 変更 `.github/workflows/umbrella-check.yml` — 全走査の step を足す。最初は警告を出すだけ（退役 ID もこの時点では警告。エラー化は model-refs-replacement）。pytest の列挙（`tests/test_check_local_configs.py` などを名前で並べている行）に新テストを追記する
- 変更 `maintenance/docs/model-selection.md` — 検査の節

## 決定事項・注意点／落とし穴

- 検出は「プロバイダ別の ID パターン」で拾う。Anthropic のハイフン区切り（`claude-haiku-5-5`）とドット区切り（Copilot の `claude-haiku-4.5`）、OpenAI（`gpt-*`・`o*-mini`）、Google（`gemini-*`）、ClinePass（`cline-pass/*`）、cursor（`cursor-*`・`grok`・`composer`）を対象にする。OpenRouter の `<author>/<model>` はパスと紛れるので、既知の author（`tools/openrouter` の `DEFAULT_PROVIDERS` 程度）に限る。パターン自体も SSOT 側に置くか、スクリプトに置くかを実装時に決める。エイリアス（`haiku` 等の単語）は誤検出が多すぎるので拾わない。エイリアスの妥当性は Step4 の agentflow 側で見る。
- 走査対象外: `skills/**/output/**`（上流ドキュメントのミラー）、ロックファイル、`node_modules`、`.lock.yml`（GitHub Agentic Workflows のコンパイル結果は `.md` 側で見る）。テスト・fixture・日付付きの検証記録は SSOT の `allow` に理由付きで書く（コード側にハードコードしない）。
- pre-commit で全走査すると、無関係なコミットが既存の不一致で止まる。pre-commit は staged ファイルの退役 ID だけ、未登録・期限切れの警告は just と CI に限る。
- Junction を辿らない（`git ls-files --recurse-submodules` ベースにする）。
- `surfaces` の `verified_at` の期限切れも警告にする（OpenRouter で追えない ID の陳腐化対策）。
- SSOT の形（Step2 で確定）: `models[].surfaces[]` は `{core, id, verified_at?, how}` で、`verified_at` の無い surface は未確認（推奨扱いにしない）。`models[].exception` があるモデルは役割の下限の検査から外す（OpenRouter に無い Cursor の自社モデルは `openrouter`・`evaluated` も無い）。`retired[].pattern` は `fnmatch` を ID 全体に当てる（`claude-sonnet-5` が `claude-sonnet-5-5` に当たらないよう、部分一致にしない）。
- `reviewed_at` の期限切れを pre-commit でエラーにすると、期限が来た日に全コミットが止まる。警告に留める。

## ルール更新ポイント

- `maintenance/docs/model-selection.md`: 検査の範囲・`allow` の書き方・エラーと警告の区別
- `maintenance/docs/lefthook-automation.md`: pre-commit に足したジョブ（登録は model-refs-replacement）

## 進め方

- **実行主体**: メイン。正規表現の誤検出の洗い出し（全走査の結果を分類するだけ）は Explore サブエージェントに委任してよい。
- **TODO化**: 「検査スクリプト＋テスト」「just（ルート転送含む）・CI への組み込み」の 2 コミット。

## 実行中に判明した変更

- 実装（2026-12-17）: ID のパターンはスクリプト側に置いた（命名規則はモデルの採否と別に変わるため）。OpenRouter の `<author>/<model>` は model 部分に数字を含むものだけを拾う（`openai/codex-action`・`google/docs`・`openai/v1` の誤検出を避ける）。`:free` などの接尾辞は照合で外す
- `--staged`（退役 ID だけ）と `--warn-only` を実装した。pre-commit への登録と CI のエラー化は [model-refs-replacement](../model-refs-replacement/rough/01-initial-idea.md) に移した（当初は Step6）
- 追加の警告: 役割の下限割れ（`exception` 無し）と、どのファイルにも当たらない `allow`
- `allow[].ids` は省略可（省略時はそのパスの全 ID）。初期値に `plans/**` とテストのグロブを入れた。`lefthook-automation.md` は pre-commit 登録時（model-refs-replacement）に更新する
