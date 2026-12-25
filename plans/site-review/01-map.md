---
type: Plan Step
---

# Step 01: AI なしで巡回し、画面つきの地図を出す

## やること

- `site-review map <URL>` で、同じオリジンのページを `sitemap.xml` とリンクからたどり、サイトの記録と地図の HTML を作る。
- `--scope <パス>` で範囲を絞り、`--name` で記録の名前を付けられるようにする。
- `site-review login <URL>` で窓を開き、ユーザーのログインをプロファイルに残す。`map` はそのプロファイルを使い、途中で人に聞かない。
- ユーザーに地図を見てもらい、「サイトのまとめ」として役に立つ形かを聞く。課金は無い。

### 1 ページごとに記録するもの

- URL、タイトル、見出し、HTTP の状態、本文から作った指紋（次回に変わったかを見る）
- リンク: 行き先、表示名、ページ内の位置（ヘッダー・本文・フッターなど）
- 画像: PC 幅とスマホ幅。上端から 1 画面分と、ページ全体
- 事実: 横スクロールの発生、コンソールのエラー、壊れたリンク

### 地図の HTML

- 似たページをまとめた図、入口からの深さ、行き止まり、`sitemap.xml` にあるのにどこからもリンクされていないページ
- 図のページを選ぶと画像とリンクが見える
- 巡回しなかったもの（上限、別オリジン、リンクに現れない移動）

## 読むべきファイル

**そのまま従うため（優先度: 高）**

- `workflow/docs/coding-conventions.md` — 設定・ログ・テストの規約
- `skills/plugins/browser/skills/using-playwright-cli/SKILL.md` と `references/site-recon.md` — コマンドと、巡回の順番・マナー
- `docs/topics/browser-automation/site-recon.md` — リンク収集で取りこぼすものの実測

- `skills/plugins/browser/skills/sharing-browser-with-user/SKILL.md` と `references/`（`profiles.md`・`scripted-automation.md`） — ログインの受け渡しと禁止事項

**書き方を参考にするため（優先度: 中）**

- `workflow/playwright-app/scripts/vertical_slice/cli_executor.py` — `### Error` での成否の判定、許可リスト
- `maintenance/auto-refactor/auto_refactor/state.py` — 途中で落ちても壊れない保存

## 触るファイル

- `workflow/site-review/pyproject.toml`・`README.md`・`AGENTS.md`・`CLAUDE.md`（新規）
- `workflow/site-review/site_review/`（新規） — ブラウザ、巡回、記録、ページのまとめ、地図の HTML、CLI
- `workflow/site-review/tests/`（新規）
- `workflow/README.md`・`workflow/.gitignore`・`maintenance/docs/repo-layout.md`（変更） — 一覧、`data/` と `.playwright-cli/` の除外
- `pyproject.toml`・`uv.lock`・`justfile`・`registry/device-setup.yaml`（変更）

## 決定事項・注意点

- 記録は `workflow/site-review/data/<サイト名>/` に置き、gitignore する。最初から「サイトの記録」と「1 回の実行の証跡」を分け、Step 04 で作り直さずに済むようにする。名前の既定はオリジンから作る。ローカル版と公開版、ポート違いを同じサイトとして溜めたいときは `--name` でそろえる。
- **URL をコマンドの引数で渡さない。** Windows の `playwright-cli` は `.CMD` なので、`&` を含む URL は途中で切れ、続きがコマンドとして実行される（確認済み）。巡回先は外部の文字列なので、ファイルに書いて `run-code --filename` で渡す。`&` と `%` を含む URL をテストに入れる。
- 開くのは HTML だけにする。ZIP などは HTTP で状態だけを確かめ、壊れたリンクと混同しない。`playwright-cli` から HTTP の状態を取る方法は未確認なので、最初の作業単位で決める。
- プロファイルの置き場と `BROWSER_PROFILES_ROOT` の決まりはスキルに合わせる。スキルのスクリプトは呼ばない（`workflow/` だけを clone すると無いため）。同じプロファイルは同時に 2 つ開けないので、使用中なら理由を出して止まる。
- 開始時と 1 ページごとに URL を見て、認証の画面に移っていたら撮らずに止める。それまでの記録は残し、`login` のあと続きから進める。認証への移動を、壊れたリンクや別オリジンに数えない。
- ログインが要るサイトでは、HTTP の状態もブラウザの中から確かめる。外から取ると、すべて認証への 302 になる。`robots.txt`・`sitemap.xml` が認証へ移るときは、無いものとして扱う。
- ログイン後の画像と文章には個人の情報が入りうる。`data/` の外に出さず、不要になった記録を消す方法を用意する。
- ページ数・間隔などの上限は、このステップでは CLI の引数とコードの既定値で持つ。
- URL は、断片と計測用のクエリを落としてそろえる。ほかのクエリは残し、同じ型として上限で抑える。
- 似たページのまとめは、パスの形（ID は 1 つにまとめる）を主に、見出しの構造を補助にして決める。見出しの無いサイトがあるため。同じ型は数件だけ開く。まとめ方が悪いと以降の評価が全部ずれるので、結果を地図に必ず出す。
- 移動は `goto` だけにし、クリックも入力もしない。`logout`・`sign_out`・`delete` などを含む URL（oauth2-proxy の `/oauth2/` 以下も） はたどらない。`robots.txt` に従う。外部サイトでは `site-recon.md` の決まり（20 ページまで、1 秒以上の間隔、429・503 で中止）も守る。
- SPA に対応する（[Step 07](07-login-check.md) の実測）。
  - リンクは描画のあとに現れるので、リンク数と本文の長さが変わらなくなるまで、上限つきで待ってから記録する。
  - 存在しないパスも 200 を返すことがある。壊れたリンクは HTTP の状態だけで決めず、開いたあとの URL も見る。別の URL へ移ったら、移動先と一緒に記録する。
  - `robots.txt`・`sitemap.xml` は、200 でも中身が HTML なら無いものとして扱う。
  - タイトルが全ページ同じで、見出しも無いことがある。ページの名前は、見出し、そこへのリンクの表示名、パスの順で決める。
- `iframe` の行き先もたどる。`a[href]` だけだと `/frames/` の網羅率が 40% にとどまった実測がある。
- `playwright-cli` は失敗しても終了コード 0 を返すので、出力で判定する。セッションには専用の名前を付け、異常終了でも閉じる。
- ページ全体の画像は、遅延読み込みで下が空白になることがある。撮る前に下まで送る。
- 正解の確認には `tools/browser/test-sites/` の `/catalog/` を使う。トップへのリンクから全テストサイトへ広がるので、`--scope /catalog/` を付ける。正解は 8 URL・4 種類（`item.html` が 5 件）で、リンクの無い `complete.html` は見つからないのが正しい。

## ルール更新ポイント

- `workflow/site-review/AGENTS.md`（新規）に、構成、記録の置き場所、「巡回は状態を変えない」を書く。

## 作業単位

- [ ] パッケージの枠と、`playwright-cli` を安全に動かす部分
- [ ] 巡回とリンクの記録（`/catalog/` と `/frames/` で網羅を確認）
- [ ] ログインの持ち越しと、切れたときの停止（`/auth/` で確認）
- [ ] 画像と事実の記録
- [ ] ページのまとめと地図の HTML。`site/skills-site` とログインの要るサイトで作り、ユーザーに見てもらって感想を反映

## 進め方

メインが進める。最後の項目でユーザーの感想を待つ。聞くことは「サイトの全体が分かるか」「まとめ方は自然か」「足りない・邪魔なもの」の 3 つ。
