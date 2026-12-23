# auto-refactor

このリポジトリのコードを、使い捨てのクローンの中で自動リファクタするための仕組み。いまあるのは AI を呼ばない土台だけで、候補を選んで直すループはまだ無い（[プラン](../../plans/auto-refactor/00-overview.md)）。

- **作業用クローン** — サブモジュールと依存を含む写しを `~/.local/share/auto-refactor/<id>/repo` に作る。作業中のツリーには触れず、push もできない
- **ゲート** — 差分を渡すと、合否と理由を返す。コミットの監査にも使える

## 使い方

アンブレラのルートで動かす。

```sh
uv run auto-refactor create demo              # クローンを作り、依存を入れる（約 25 秒）
uv run auto-refactor test demo                # クローンの中で全テスト（グループ名で絞れる）
uv run auto-refactor gate demo --spec spec.json --out result.json
uv run auto-refactor gate demo --spec spec.json --commit <SHA>   # コミットを親と比べる
uv run auto-refactor reset demo               # HEAD へ戻し、未追跡のファイルを消す
uv run auto-refactor remove demo              # クローンを消す
```

クローンに入るのは、アンブレラがコミットで記録している内容だけ。未コミットの変更は、`create` が「入らないもの」として表示する。

`gate` の終了コードは、合格が 0、不合格が 1、設定や状態の誤りが 2。

## 仕様（`--spec`）

パスはアンブレラからの相対。

```json
{
  "kind": "metric",
  "repo": "tools",
  "files": ["tools/textgraph/textgraph/scan.py"],
  "targets": [
    {
      "tool": "lizard",
      "rule": "cognitive-complexity",
      "path": "tools/textgraph/textgraph/scan.py",
      "symbol": "scan"
    }
  ]
}
```

| キー              | 意味                                                                                                    |
| ----------------- | ------------------------------------------------------------------------------------------------------- |
| `kind`            | `metric`（指標の候補）・`design`（設計の候補）・`tests`（先に足すテストだけの変更）                     |
| `repo`            | 変えるリポジトリ。サブモジュールのパスか `.`                                                            |
| `files`           | 変えてよいファイル                                                                                      |
| `targets`         | `metric` で消す指摘                                                                                     |
| `allowed_surface` | 変えてよい外から見える項目。ゲートの理由に出る名前（`パス::関数`・`help:...`・`key:...`）をそのまま書く |
| `test_rewrites`   | import 先と patch の差し替え先だけを書き換えてよいテスト                                                |
| `guard`           | `tests` で守りたい関数（`パス::関数`、メソッドは `パス::クラス.メソッド`）                              |

## 検査

上から順に流し、最初の不合格で止まる（`--keep-going` で続ける）。検査が例外で止まったときも不合格にする。

| 検査       | 見るもの                                                                                         |
| ---------- | ------------------------------------------------------------------------------------------------ |
| `scope`    | 仕様に無いファイル・対象外（`scope.toml`）・別のリポジトリ・判定に使うファイルの変更             |
| `cheating` | `noqa`・`type: ignore`・skip などの追加、設定の変更                                              |
| `tests`    | テストの変更、収集されるテストの減少                                                             |
| `form`     | 整形・ruff・型検査が変更前より悪くなったか、生成物のずれ                                         |
| `surface`  | 公開の関数・引数、CLI のヘルプ（サブコマンドも）、設定キーと環境変数の名前                       |
| `behavior` | 変えたパッケージと、それを使うパッケージのテスト。変更前から落ちる・揺れるテストは除く           |
| `guard`    | 変える関数を変更前のテストが通っているか、わざと入れた不具合に気づくか                           |
| `metrics`  | 狙った指摘が消え、新しい指摘と超過分の複雑度が増えていないか、意図的な複製の片方を変えていないか |

「レビューで見る」と出るものは、不合格にはしないが、機械では判断できない点。

## 限界

- 守りの強さを測れるのは Python の関数だけ。TS/JS の変更は `guard` で不合格になる。モジュール直下のコードは測らず、変わったことだけを知らせる。
- テストの無いパッケージのコードは不合格になる。先に `kind: "tests"` でテストを足す。
- 設定キーの検査は、設定を読むファイルらしいものの添字と `.get()` の文字列だけを見る。

## テスト

```sh
uv run --directory maintenance/auto-refactor pytest
```

直列で 1 分半ほど。小さな Git リポジトリを一時フォルダに作り、本物の解析とテストを流す。
