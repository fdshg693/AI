---
type: Plan Step
status: implementing-done
---

# 03. 文書と利用側の追随

## やること

検索の対象が広がったことを、skill-tools の文書・コンパニオンスキル・リポジトリの規約に反映する。検索結果をスキルとして扱っている `skill-search` エージェントに `--kind skill` を付ける。

## 読むべきファイル・実行推奨Grep

**直す箇所を洗い出すため（優先度: 高）**

- Grep: `index search|index build` を `docs maintenance tools/_plugin tools/skill-tools skills skill-tools.example.yaml` に対して — 「スキルだけ」と書いた説明と、`--kind` なしの呼び出し
- 読む: `maintenance/plugin/agents/skill-search.md` — 結果をすべて `SKILL.md` とみなす手順

**変更手順を確認するため（優先度: 中）**

- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`、`maintenance/plugin/skills/committing/SKILL.md`

## 触るファイル

`tools/` の中:

- 変更: `tools/skill-tools/docs/index-and-search.md`・`tools/skill-tools/README.md` — 対象の種類、API に送る範囲、JSON のキー
- 変更: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`・`README.md` — `--kind` の使い分けと `meta.version`

アンブレラ:

- 変更: `maintenance/plugin/agents/skill-search.md` — `--kind skill` を付け、スコアの目安を直す
- 変更: `maintenance/docs/skill-tools-contract.md` — 目的の表と、検索の入力になる項目
- 変更: `maintenance/docs/repo-tools-config.md`・`registry/repo-tools.yaml` のコメント — 「`description` を解決するのは `tools list` だけ」という説明。ルートの `repo-tools.yaml` は生成コピーなので pre-commit に任せる
- 変更: `docs/integrations/cli-tools.md` — 検索の説明
- 更新: `tools` のサブモジュールポインタ

## 決定事項・注意点／落とし穴

| 決定                                                                          | 理由                                                                                                   |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `skill-search` エージェントはスキルだけのままにする                           | 役割が「読み込むスキルの候補を返す」こと。フックやツールを混ぜると、返した候補を読み込めない           |
| `skill-search` の「スコア 0.35 未満なら再検索」を、順位と内容での判断に改める | RRF のスコアは最大でも約 0.033（`2 / 61`）で、今の目安では常に再検索になる。同じ行を触るので一緒に直す |

- **`--kind` は 0.21.0 以前の CLI ではエラーになる**。この端末は editable で入れているのですぐ反映されるが、他の端末は pull が要る。`skill-search` の変更は `tools/` のポインタ更新と同じコミットに入れる。このエラーも終了コード 2 で「インデックス未生成」と同じなので、`skill-search` の手順 3 に、メッセージが未知の引数なら build せず CLI の更新を案内する、と足す。
- GitHub source ではツールを検索できても `tools install` はできないことを、`index-and-search.md` とコンパニオンスキルに書く。
- 生成物（`tools/_plugin/my-tools/skills/CATALOG.md`・`docs/cli-reference.md` など）は手で直さず、pre-commit に任せる。

## 計画との差分

- `maintenance/docs/model-selection.md` の「skill-tools のスキル検索」という説明も直した。
- GitHub source での build は未認証の API 上限では終わらないと分かったので、`index-and-search.md` に `GITHUB_TOKEN` が要ることを足した（[検証結果](progress/03-docs-and-completion.md)）。

## ルール更新ポイント

- `maintenance/docs/skill-tools-contract.md`: ツールとフックの `description` も意味検索の入力になるので、一行で何ができるかが分かるように書く、と足す。フック・ツールのカタログが読めないと `index build` がその種類を警告して飛ばすことも足す。

## 進め方

- **実行主体**: メイン。
- **TODO 化**: `tools/` の文書で 1 コミット、アンブレラで 1 コミット。
- **検証**: 最初の Grep をやり直して説明の漏れが無いことを確かめ、`skill-tools index search --kind skill` を `skill-search` の手順どおりに 1 回実行する。GitHub source での `index build` の所要時間を測る（01・02 で未計測。トークン無しでは API の上限に当たりやすいので `GITHUB_TOKEN` を設定する）。完了記録を `progress/` に書いてから、全体を `implementing-done` にする。
