---
type: Plan Step
status: implementing-done
---

# Step 8: スキルの同期と実パッケージでの確認

## やること

使い方スキルを新しい動きに合わせ、着手前と同じパッケージで効果を測り直す。

## 読むべきファイル・実行推奨Grep

- 優先度 高: [`SKILL.md`](../../tools/_plugin/my-tools/skills/inspecting-python-libraries/SKILL.md)、[`changing-skills-and-tools`](../../maintenance/plugin/skills/changing-skills-and-tools/SKILL.md)、[`committing`](../../maintenance/plugin/skills/committing/SKILL.md)
- Grep: `pyinspect`（`*.md`・`*.yaml`）— ほかに古くなった説明が無いか。`tools/README.md` と `discovering-skills` の 2 ファイルは必ず見る

## 触るファイル

### 変更

- `tools/_plugin/my-tools/skills/inspecting-python-libraries/SKILL.md` — 次の点と `meta.version`
  - 場所を知りたいだけなら `--symbol`、版の違いなら `--diff` を使う
  - `--diff` にはクラスのメソッドの違いが出ない。版ごとに `--symbol` で引くか、両方の版のファイルを比べる
  - 公開名は `Public surface` を先に見る
  - 「`--import` は依存のあるパッケージでは失敗が本線」を消し、依存のコードも動くと書く
  - `Large files` にあるファイルは、`--symbol` か Grep で行を絞ってから読む
  - `--symbol` で stdout が空のときの読み方（終了コード 4 と 6）
  - 「wheel」と限定している説明を、sdist も含む形にする
- 同じフォルダの `README.md`
- Grep で見つかった、古くなった説明

## 決定事項・注意点／落とし穴

- スキルにはオプション表や終了コード表を写さない。判断だけを書く。
- 端末側の設定は増えないので、`registry/device-setup.yaml` は変えない。`uv` が要るのは、これまでどおり `--import` のときだけ。
- カタログなどの生成物は手で直さない。コミット時に作り直される。
- CLI の版は pre-commit が自動で上げる。
- 効果の確認は実際の PyPI を使う。出力先はリポジトリの外の一時フォルダにする。

## 実行中に判明した変更

- 測り直しの結果は [progress/08-verification-results.md](progress/08-verification-results.md)。`APIRouter.get` のシグネチャに着くまでに読む量は、286,951 バイトから 731 バイトになった。
- 索引は、numpy 以外では着手前より大きくなった（公開名とシグネチャを足した分）。
- Grep で見つかった古い説明は、`discovering-skills` の `BEST_PRACTICES.md` の 1 行だけ。sdist と版の違いを足した。`tools/README.md` はリンクだけなので変えていない。
- 新しい不具合は見つからなかった。Step 9 の一覧は変えていない。

## ルール更新ポイント

- 上の `SKILL.md`。ほかには無い。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「スキルの同期」「測り直し」「コミットとポインタの更新」の 3 つ。
- **完了条件**:
  - 着手前と同じ 12 パッケージ（requests・pydantic・boto3・beautifulsoup4・fastapi・numpy・torch・pyspark・attrs・google-cloud-storage・six・typing-extensions）で、概要の表と同じ項目を測り、progress に残す。
  - fastapi の `APIRouter.get` のシグネチャに着くまでに読むバイト数を、着手前（索引と `routing.py` の全体）と比べる。
  - 全テストが通る。コミットは `tools`、アンブレラの順に行う。
