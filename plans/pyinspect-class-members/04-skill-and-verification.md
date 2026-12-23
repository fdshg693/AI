---
type: Plan Step
status: ready
---

# Step 4: スキルの同期と実パッケージでの確認

## やること

使い方スキルを新しい動きに合わせ、実際の PyPI のパッケージで効果を測り直す。

## 読むべきファイル・実行推奨Grep

- 優先度 高: `tools/_plugin/my-tools/skills/inspecting-python-libraries/SKILL.md`、`maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`、`maintenance/plugin/skills/committing/SKILL.md`
- Grep: `pyinspect|inspecting-python-libraries`（`*.md`・`*.yaml`）— ほかに古くなった説明が無いか。`discovering-skills` の `BEST_PRACTICES.md` と `patterns/external-doc-research.md` は必ず見る

## 触るファイル

### 変更

- `tools/_plugin/my-tools/skills/inspecting-python-libraries/SKILL.md`
  - 「`--diff` にはクラスのメソッド・属性の違いが出ない」を消し、抜粋で切れたシグネチャは `--symbol` で引くと書く
  - 終了コード 6 で「基底クラスで引き直す」という案内を、追えない基底クラスがあるときだけの話に直す
  - `--diff` が比べるのはルート直下の公開クラスだけなので、サブモジュールだけのクラスは版ごとに `--symbol` で引くと書く
  - 継承したメンバーは、定義したクラスの名前で出ると書く
  - File tree の読み方に、畳まれたディレクトリの中は Glob・Grep で探すと足す
- Grep で見つかった、古くなった説明

## 決定事項・注意点／落とし穴

- スキルにオプション表や終了コード表は写さない。判断だけを書く。
- `meta.version` は上げる。カタログなどの生成物は手で直さず、コミット時の再生成に任せる。
- 端末側の設定は増えないので、`registry/device-setup.yaml` は変えない。
- 確認の出力先（`PYINSPECT_OUTPUT_DIR`）は、リポジトリの外の一時フォルダにする。

## ルール更新ポイント

- 上の `SKILL.md`。ほかには無い。

## 進め方

- **実行主体**: メイン。実パッケージの確認は、パッケージごとに並行して実行する。
- **TODO化**: 「スキルの同期」「測り直し」「コミットとポインタの更新」の 3 つ。
- **完了条件**: 次の結果を `progress/` に残し、全テストが通る。コミットは `tools`、アンブレラの順。
  - 索引: openai 3.76.1 が 50,000 バイト以下で、1 回の Read で最後まで読める。numpy・pydantic・httpx のツリーは畳まれない。
  - 継承: httpx の `AsyncClient.build_request` と、sqlalchemy・pydantic の継承したメソッドを 1 つずつ引き、ソースと一致する。
  - 差分: httpx 0.27.0→0.28.1、pydantic 2.9.0→2.14.4、sqlalchemy 2.0.30→2.1.10 を比べる。「削除」と出たメンバーを各 5 件まで抜き取り、新しい版で本当に使えないことをソースで確かめる。
  - 差分の大きさ: 上の 3 つの差分ファイルのバイト数を測る。50,000 バイトを超えたら、メンバーの一覧の上限（各 200 件）を見直す。Step 3 の時点で httpx 26,677・pydantic 39,203・sqlalchemy 127,638 バイトなので、sqlalchemy は見直しが要る（公開名の変更の一覧も大きい）。
  - 時間: sqlalchemy の `--diff`（両方の版が取得済み）を変更の前後で測る。2 倍を超えたら原因を調べる。
