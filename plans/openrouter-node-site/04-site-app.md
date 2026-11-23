---
type: Plan Step
status: done
---

# Step4: site/openrouter-site の静的サイト

## やること

- `site/openrouter-site/` に Vite＋TypeScript の静的 SPA を作る。データは同一オリジンの `data/models.json`（Step5 の Lambda が書くスナップショット）だけを読み、OpenRouter をブラウザから直接叩かない。
- 比較の計算はすべて `openrouter-models/core` をブラウザで呼んで行う。サイト側にロジックを書かない。
- 旧 `model-select` の HTML レポートの機能を引き継ぎ、そこに複雑な比較を足す。
  - 引き継ぎ: プロバイダ絞り込み、指標下限と bucket 幅、Pareto 表示／フル表示、入力重視・出力重視の 2 軸、ライト／ダーク、選択状態の保存
  - 追加: 領域別指数の表示（スナップショットに `domainIndexes` があるモデルだけ、行の展開や並べ比較で見せる）、価格×指標の散布図（Pareto frontier を強調）、複数モデルを選んで並べる比較表、ID・名前の検索、context length などでの絞り込み、表の列ソート、URL クエリへの状態反映（共有できる）
- スナップショットの取得時刻を画面に出す（旧レポートの `generated-at` 相当）。
- intelligence と領域別指数は Artificial Analysis 由来なので、フッタに帰属表示とリンクを出す。`domainIndexes` が無いモデルでは、その UI を出さない。
- ローカル開発用に、`core` の取得関数で `data/models.json` を作るスクリプトを用意する（Lambda と同じ関数を使う）。

## 読むべきファイル

### 移植元の UI（優先度高）

- `tools/openrouter/model-select/model_select/templates/_body.html.jinja` / `_styles.css` / `js/*.js` — 画面構成・操作・`localStorage` のキー

### サイトの前例

- `site/skills-site/package.json` / `justfile` / `AGENTS.md` — サイトのビルド・検査のレシピの置き方、アンブレラ前提の書き方
- `site/AGENTS.md` — `site/` の責務の書き方
- アンブレラの `justfile`（`skills-site-*` レシピ）— ルートから呼ぶレシピの形

## 触るファイル

- `site/openrouter-site/package.json`（新規）— 依存に `openrouter-models: workspace:*`、scripts（`dev`/`build`/`test`/`typecheck`/`snapshot`）
- `site/openrouter-site/index.html`・`vite.config.ts`・`tsconfig.json`（新規）
- `site/openrouter-site/src/`（新規）— 状態管理（URL クエリ＋`localStorage`）、表、散布図、比較表、テーマ
- `site/openrouter-site/scripts/snapshot.ts`（新規）— ローカル用に `public/data/models.json` を生成する（gitignore）。
- `site/openrouter-site/tests/`（新規）— 状態とURLの相互変換など、`core` 以外のサイト固有ロジックだけ
- `site/openrouter-site/README.md`・`AGENTS.md`・`CLAUDE.md`（新規）
- `pnpm-workspace.yaml`（変更）— `site/openrouter-site` を追加
- `pnpm-lock.yaml`（変更）— `pnpm install` で更新
- アンブレラの `justfile`（変更）— `openrouter-site-dev` / `openrouter-site-build` / `openrouter-site-check`

## 決定事項・注意点／落とし穴

- 散布図は外部 CDN を使わず、依存を足すなら npm パッケージとしてバンドルする（軽量なもの、または SVG を自前で描く）。ページを重くしない。描く前に `dataviz` スキルを読む。
- `data/models.json` が取れないとき（初回デプロイ前・障害時）はエラー表示にし、OpenRouter への直接取得にフォールバックしない（訪問者数に比例してリクエストが増えるのを防ぐ）。
- `localStorage` は try/catch で包み、使えなくても動くようにする。旧レポートのキー名は引き継がなくてよい（別オリジンになるため）。
- ビルド成果物は `dist/`。Step5 はこの `dist/` を S3 に同期し、`data/` は Lambda だけが書く。`dist/` に `data/` を含めない（同期で消し合わないよう、S3 側で prefix を分ける）。
- `site/` 単体の clone では `openrouter-models` を解決できない。skills-site と同じくアンブレラから作業する前提を README に書く。

## ルール更新ポイント

- `site/openrouter-site/AGENTS.md`（新規）: 「ブラウザから OpenRouter を叩かない」「比較ロジックは `tools/openrouter/src/core` に書く」「`data/` は Lambda だけが書く」

## 進め方

- **実行主体**: メインのエージェント。散布図など見た目の確認は `run` スキルでローカルに起動して目視する。
- **TODO化**: 「雛形＋snapshot スクリプト＋justfile」「旧レポート機能の移植」「散布図」「並べ比較・検索・URL 状態」の 4 TODO。

## 実行中に判明した変更

- Step1 の結果を反映した: 指標の切り替えをやめ、intelligence の構成要素の表示と AA の帰属表示を足した。
- Step2 の結果を反映した（2026-11-23）: AA API による分解をやめ、OpenRouter の領域別指数（`domainIndexes`）を表示する。スナップショット生成に API キーは要らない。詳細 → [progress/02-core-results.md](progress/02-core-results.md)
- Step4 の実装で決めた細部（2026-11-23）:
  - ローカルのスナップショットは `public/data/` ではなく `.local-data/models.json`（gitignore）に置き、Vite の dev / preview サーバーのミドルウェアだけが `/data/models.json` として配る。`public/` に置くと `dist/` に `data/` が入ってしまうため。
  - 画面はタブ 4 つ（ランク表・散布図・一覧・並べ比較）。並べ比較は当初パネルにしたが、領域別指数で縦に長くなり他の表を押し下げたのでタブにした。選択数はタブ名に出す。
  - 散布図の色はプロバイダ別にしない（9 系統は散布図での色の判別限界を超える）。Pareto フロンティア＝青、選択中＝橙の輪、その他＝灰。プロバイダはツールチップと一覧で見せる。ラベルはフロンティアと選択中だけに付け、重なる・はみ出すものは省く。
  - Pareto はランク表では bucket 内（旧レポートと同じ）、散布図と一覧では絞り込み後の全体で判定する。
  - URL クエリのキー: `v`・`p`（`*` は全部、空は無し、既定の 9 系統なら省略）・`min`・`step`・`mode`・`axis`・`q`・`ctx`・`var`・`sel`・`sort`・`desc`。既定値は書かない。クエリなしで開いたら `localStorage` の前回のクエリを使う。
  - 提供元の選択肢は、intelligence を持つモデルがある作成組織だけ（2026-11-23 時点で 22）。既定の 9 系統を先頭に太字で出す。
  - core に足した: `domains.ts`（`domainLabel`・`availableDomains`・`ATTRIBUTION`・`ATTRIBUTION_URL`。CLI の compare から移した）と `filterByText`（ID か名前の部分一致）。
  - ビルド成果物は `dist/index.html` と `dist/assets/*`（JS 23 KB・CSS 7 KB、gzip 前）。相対パス（`base: './'`）なので、Step5 で CloudFront のどのパスに置いても動く。
  - 確認: Playwright で、ライト・ダーク・幅 390px、データ取得失敗（404）の表示を目視した。コンソールエラーなし、狭い幅でも横スクロールなし。
