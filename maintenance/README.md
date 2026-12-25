# maintenance

このリポジトリ自身の保守に使う資料、スクリプト、設定を置く。配布対象ではなく、マーケットプレイスやスキル公開サイトには登録しない。

- [docs/](docs/README.md) — 保守の規約・設計判断をまとめた概念ドキュメント
- [plugin/](plugin/README.md) — このリポジトリ専用の保守スキルを含むプラグイン
- [scripts/](scripts/) — カタログ生成、検査、Junction 管理などの保守スクリプト
- [auto-refactor/](auto-refactor/README.md) — 使い捨てのクローンで、候補選びから採否までを無人で繰り返す自動リファクタ。使いどころは [auto-refactor](docs/auto-refactor.md)、手順は `running-auto-refactor` スキル
- [lefthook/](lefthook/) — サブモジュール向け Git hook 設定
- [skill-risk/](skill-risk/) — スキルの危うさランキングの手編集入力（変化しやすさの規則 `volatility.yaml`、ドッグフーディング台帳 `dogfood.yaml`）

配置と所有範囲の詳細は [repo-layout](docs/repo-layout.md) を参照。
