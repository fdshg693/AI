---
type: Plan Step
status: implementing-done
---

# Step 3: ロックで版が決まらない成果物の固定

## やること

`dynamic_prompt` のイメージに `uv.lock` と同じ版を入れる。Python 製 CLI の直接の依存に、「次のメジャー未満」の上限を書く。

## 計画との差分

詳細は [progress/03-pin-artifacts.md](progress/03-pin-artifacts.md)。

- デプロイまで済み、Step 2 で見つけた「言語が消える不具合」は公開中のサービスでも直った。
- プロンプトは `cloud:prompts:upload` を使わず、`instructions.yaml` だけを上げた。GCS にだけある `languages/de.yaml` が消えるため（ユーザーの決定）。**手元に取り込むまで、このタスクを使うと `de.yaml` が消える。**
- uv のイメージは 0.14 系ではなく 0.13.15 にした。0.14.0 は公開から 5 日で、待機期間の 7 日に足りない。[Step 4](04-align-toolchain.md) で上げる。
- ビルドごとのタグは `infra/terraform/mcp_image.auto.tfvars`（gitignore）で `terraform` に渡す。管理 Web だけをデプロイしても、ビルド済みで未適用の MCP イメージがあれば一緒に切り替わる。
- 本体は、編集可能な形のままにした（`prompts/` をソースの場所から探すため）。
- `tzdata` には上限を付けない（年が版の先頭に来るデータのため）。

## 読むべきファイル

- 優先（イメージ）: [`Dockerfile`](../../mcps/dynamic_prompt/infra/Dockerfile)、`mcps/dynamic_prompt/taskfiles/cloud/mcp.yml`・`taskfiles/local/`、`mcps/.gcloudignore`・`.dockerignore`、`docs/INFRA.md`
- CLI: [`repo-tools.yaml`](../../registry/repo-tools.yaml)（対象の一覧）、各 `pyproject.toml`、`maintenance/scripts/release/bump_tool_versions.py`

## 触るファイル

イメージ（`mcps`）:

- `mcps/dynamic_prompt/infra/Dockerfile` — 書き出した一覧から入れる。uv のイメージを版のタグにする
- `mcps/dynamic_prompt/taskfiles/cloud/mcp.yml`、`taskfiles/local/` — ビルドの前に `uv export --frozen` で一覧を作る
- `mcps/.gitignore`・`mcps/.gcloudignore` — 一覧はコミットせず、アップロードには含める
- `mcps/dynamic_prompt/Taskfile.yml`、`infra/terraform/` のイメージの変数 — ビルドごとに違うタグかダイジェストを渡す
- `mcps/dynamic_prompt/docs/INFRA.md` — 手順と、ロック無しの `uv sync`・起動時の `uv run` の説明

CLI:

- `tools`: `llm/aim`・`llm/imagegen`・`llm/my-agents`・`azspeech`・`pyinspect`・`skill-tools`・`interactive-cli-wrapper`・`coding-agent/agents-rules`・`coding-agent/ai-usage`・`web-research/` の 6 つ
- `workflow`: `agentflow`（任意の依存も）・`claude-docker`・`issue-to-pr`
- `uv.lock`

## 決定事項・注意点／落とし穴

- **Step 2 が済むまで始めない。** `uv.lock` が 3 系のまま固定すると、公開中のサービスが 3 系へ戻る。
- **Step 2 の修正のデプロイも、ここで行う**（ユーザーの了承があれば、先に単独で行ってよい）。サーバーを先に切り替え、そのあとで `cloud:prompts:upload` を行う。新しい `instructions.yaml` は `language` 引数を渡すよう指示するので、先に上げると、引数を知らない古いサーバーで失敗する。
- `cloud:prompts:upload` は、手元に無いファイルをバケットから消し、管理画面での編集を上書きする。先に差分を確かめる。
- **イメージのタグが `latest` に固定されているので、`terraform apply` をしても新しいイメージに切り替わらないおそれがある。** `/health` は古い版でも成功する。ビルドごとに違う値を渡し、切り替わったことを必ず確かめる。
- `uv export` は、そのままだと本体を `-e ./mcps/dynamic_prompt` として書き出す。ビルドの基点は `mcps/` なので、このパスは無い。`--no-emit-project` で除き、本体は依存を解決させずに別に入れる。
- uv のイメージは、この時点で Step 4 と同じ 0.14 系にする。
- 一覧はデプロイのたびに作る。コミットすると、`mcps` のコミットとアンブレラの `uv.lock` の更新が互いを待つことになり、ずれやすい。代わりに、`mcps` だけを clone した状態ではデプロイできなくなる。アンブレラが無ければ、分かるメッセージで止める。
- `.gcloudignore` は `.gitignore` を取り込んでいる。除外を打ち消さないと、一覧が届かずにビルドが失敗する。`gcloud meta list-files-for-upload` で確かめる。
- 起動コマンドの `uv run` は、起動時に依存を解決し直すことがある。入れた環境を直接使う形にする。
- 今は編集可能な形でインストールされている。形を変えるなら、`prompts/` などをソースの場所から探していないかを確かめる。
- CLI の上限は、`uv.lock` に入っている版の次のメジャー未満にする。0.x は次のマイナー未満（`httpx>=0.27,<0.29` など）。版の指定が無い依存には、下限も今のロックの版で書く。
- 上限はワークスペース全体で両立しなければならない。`uv lock` で確かめ、**入る版が変わらないこと**を差分で見る。
- `tools` をマージすると、Release 対象の CLI の新しい版がまとめて出る。上限はリリースの内容なので、これでよい。
- ワークスペース内の依存（`tav-cli`・`mslearn-cli`・`claude-docker`）は対象外。単体スクリプトの依存は、中身を触るときに範囲を書く（方針は Step 5 の文書に載せる）。

## ルール更新ポイント

- `maintenance/docs/tool-conventions.md`・`uv-workspace.md`: 新しい CLI の依存に上限を書くこと。`uv tool install` は `uv.lock` を使わないこと。

## 進め方

- **実行主体**: メイン。CLI の上限の記入はサブエージェントに任せてもよい。
- **TODO化**: 「イメージ」「CLI の上限」「デプロイと確認」の 3 つ。
- **完了条件**: 手元でビルドしたイメージの版が `uv.lock` と一致する。全メンバーのテストが通る。**デプロイはユーザーの了承を得てから行い**、新しいリビジョンのダイジェスト、中の `fastmcp` の版、`/health`、言語の受け渡し（`determine_language` のあとに `language` を渡して `get_past_topics` を呼ぶ）を確かめる。`task cloud:mcp:deploy` は管理 Web も含む `terraform apply` を行うので、先に `plan` の差分を見せる。
