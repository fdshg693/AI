---
type: Plan
status: planning-breakdown
steps:
  ci: todo # aim の型検査とテストを CI で動かす
  install-builds: todo # install の文字列にビルドを入れる
  docs: todo # tool-conventions.md の .env の例と、キーの検査
  wrap-up: todo
---

# aim の CI と導入コマンドの直し 実装プラン

## やること

`aim` を Python 製から Node 製に入れ替えて残った、アンブレラ側の問題を直す。

- **ci**: `aim` の型検査とテストを CI で動かす。Python 版の pytest は動いていたが、今は何も動いていない。
- **install-builds**: `aim` の `install`（`cd tools/llm/aim && pnpm add -g .`）はビルドをしない。`dist/` は git に無いので、新しい clone で `skill-tools tools install aim` を使うと、動かない `aim` が入る見込み（未実行）。
- **docs**: `.env` を読まない tav を `.env` の例に挙げている所と、`skill-tools doctor` のキーの検査を直す。

## 読むべきファイル・実行推奨Grep

**CI のジョブの形を確かめるため（優先度: 高）**

- 読む: `.github/workflows/umbrella-check.yml` の `npminspect` — uv の workspace に無い Node のツールを検査している見本
- 読む: `maintenance/docs/ci-policy.md` と `maintenance/scripts/check/ci_budget.py` — ジョブを足すときの決まり

**導入コマンドを揃えるため（優先度: 高）**

- 読む: `registry/repo-tools.yaml` の `npminspect` — `pnpm install && pnpm build && pnpm add -g .` にしている見本
- Grep: `cd tools/llm/aim && pnpm add -g`（`node_modules/`・`output/`・`CATALOG.md` を除く。サブモジュールも）

## 触るファイル

- `.github/workflows/umbrella-check.yml`
- `registry/repo-tools.yaml` の `aim`、`registry/meta_field.yaml` の例
- `registry/device-setup.yaml` の `openrouter-key`
- `maintenance/docs/tool-conventions.md` — 「固定パスの `.env`」の節の、パッケージ化したツールの例（`tav_core/environment.py`）
- `maintenance/docs/tool-companion-skills.md` の例
- skills と tools: `requires_install` に aim の導入コマンドを書いたスキル（`aim-cli`・`writing-skill-web`、`ai-sdk-docs` などの docs 系）と、その `README.md`・本文

## 決定事項・注意点／落とし穴

| 決定                                                          | 理由                                                                             |
| ------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| `aim` の `install` は `npminspect` と同じ形にする             | 同じ事情のツールで既に使っている                                                 |
| `skills` の `requires_install` は、`install` と同じ文に揃える | 食い違うと、どちらが正しいか分からない。スキルを直すので `meta.version` も上げる |

- `skill-tools doctor` は環境変数だけを見る。キーを `tools/llm/aim/.env` にだけ置くと、`aim` は動くのに `openrouter-key` が `missing` のまま出る。`pwdo`・`pwq`・`skill-tools index` は aim の `.env` を読まないので、`missing` を消すのではなく、説明に「`aim` だけなら `.env` でもよい」と足す。
- `linear-cli`・`pwq`・`pwdo` の `install` にもビルドは無い。同じ問題があるかは、着手時に確かめる。
- `pnpm-workspace.yaml` のパスを変えずに `pnpm install` する限り、`pnpm-lock.yaml` は変わらなかった。パスを変えたときは、関係の無い `ai` と `zod` の版まで上がった。
- `aim` のテストは本物の `logs/` に書く。CI では害が無い。直すのは tools の `plans/aim-followups.md`。

## ルール更新ポイント

- 新しい規則は足さない。`maintenance/docs/tool-conventions.md` の例を直すだけ。

## 進め方

- **実行主体**: メインエージェント。`requires_install` の置き換えは、範囲を渡してサブエージェントに任せてよい。

## 報告事項

## 完了記録
