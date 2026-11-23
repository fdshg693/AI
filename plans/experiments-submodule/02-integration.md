---
type: Plan Step
status: implementing-done
---

# サブモジュール登録と受け入れ確認

## やること

アンブレラの隣にある `../AI-experiments/` の作業ツリーから初版を作成し、取得可能にしてアンブレラに登録する。新規 clone と実験側の単独利用を両方確認する。

## 読むべきファイル

- `.gitmodules`、`templates/.links.yaml`、`templates/lefthook.yml`、`maintenance/docs/repo-layout.md`、`maintenance/docs/branch-and-pr-workflow.md` で登録・フック・PR の既存手順を確認する。
- `.github/workflows/` の再帰 checkout と `maintenance/scripts/` のサブモジュール列挙を確認する。固定列挙は用途を確認してから更新する。

## 触るファイル

- 実験側の `.links.yaml`、`lefthook.yml`、`.gitignore`。既存モジュールに合わせて共有 plans とコミット手順を参照し、ローカル設定と非共有の作業領域を除外する。
- アンブレラの `.gitmodules`、`experiments` の gitlink、`README.md` の手編集部分、`AGENTS.md`、`maintenance/docs/repo-layout.md`、`maintenance/plugin/skills/exploring-this-repo/SKILL.md` の構成一覧。スキル更新時は既存の版数規約を適用する。

- フックのサンプルは実験側の `.claude/skill-tools.hooks.example.yaml` に置く。対応するローカル設定のパスを `registry/local-configs.yaml` に宣言する。構成一覧を持つ `maintenance/docs/index.md`、`maintenance/docs/gh-actions-lifecycle.md` と `justfile` のコメントも合わせる。

- 作業用コピーの除外範囲を `.prettierignore` と `maintenance/scripts/skill/util/` で調整する。

## 決定事項

- 所有者の指定により `fdshg693/AI-experiments` は公開する。標準の HTTPS URL で利用者・CI が初版を取得できる。
- 実験側の初版を main に取り込み、そのコミットを先にリモートへ反映し、アンブレラの作業ブランチで `git submodule add <URL> experiments`。取得できるコミットを gitlink に記録する。
- 一時 clone で `just sub-init`、`just sub-status`、`just links-sync` を実行し、記録した版と参照先を確認する。実験リポジトリだけを clone した場合もケースの開始・再開に必要な文書と雛形が読めることを確認する。
- 一時領域で仮データのケースを作り、対象を一つから二つに増やす。一方を提案、もう一方を観察中として、反映先・根拠・次回の判断時機を別々に追えること、休止後も成果物を開けることを確認する。

- 一時 clone のケースに SKILL.md の作業用コピーを置き、共通フックとカタログ生成を通す。実験のコピーが意図せず書き換わったり配布対象に入ったりした場合は、`maintenance/docs/skill-md-commits.md` から該当処理を特定し、対象範囲を修正して再検証する。

## ルール更新ポイント

repo-layout の配置基準と README に長期実験の用途・取得方法を書く。配布カタログには実験用コピーを登録せず、原本の変更は所有リポジトリで扱う。

## 実行中に判明した変更

共通のメタデータ補完・版数チェックと Markdown の自動整形から `experiments/` の作業用 `SKILL.md` を除外する。対象範囲の詳細は [skill-md-commits](../../maintenance/docs/skill-md-commits.md) に記載する。既存サブモジュールの未 push の固定版は一時 clone だけに補い、記録した版で検証した。

## 進め方

実装担当が実験側の初版、アンブレラ登録の順でレビュー単位を分け、取得確認と仮ケースの結果をプランの完了記録に残す。
