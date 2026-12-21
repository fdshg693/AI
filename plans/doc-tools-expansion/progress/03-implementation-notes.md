# Step 03 実装メモ

[../03-import-marp-deck.md](../03-import-marp-deck.md) の実行記録。2026-12-21、WSL2（Ubuntu 24.04）、pnpm 11.15.0、marp-cli 4.5.1、mermaid-cli 12.2.0、Linux 側の `/usr/bin/google-chrome`。検証ファイルは `temp/marp-deck-test/`（コミットしない）。

## 動作確認

リポジトリのルートから、SKILL.md のコマンドどおり（`cd` なし、パス指定）に実行した。

| 手順                                    | 結果                                                     |
| --------------------------------------- | -------------------------------------------------------- |
| mermaid-cli `-p puppeteer.json` で SVG  | 成功                                                     |
| marp `--images png --allow-local-files` | `slide.001.png`・`slide.002.png`。日本語・SVG 図とも表示 |
| marp `--pptx`                           | 成功。`ppt/notesSlides/` に発表者ノートあり              |
| marp `--pdf`                            | 成功                                                     |
| marp（HTML）                            | 成功                                                     |

## 予定外の事実

- `--no-stdin` なしの marp-cli は、Bash ツールから実行すると 6 分以上何も出さずに止まった（ブラウザも起動していなかった）。`--no-stdin` を付けると全形式が数秒で終わった。mermaid-cli は止まらない。Step 02 の調査では起きなかった（標準入力の状態が違った可能性がある）。

## 完了条件の確認

- `temp/marp-deck/` 固有の記述（`reading/`・`workspace/`・design-practice・WALKTHROUGH・ANSWER.md・scenarios/・`work/03`・Windows の Edge のパスを書いた設定ファイル）は marp-deck の SKILL.md・outline-template.md に残っていない（`grep` で確認。README.md の「取り込み元からの変更」だけが外したものとして言及する）。
