# Step 1 調査: 東日本の公式料金

2026-11-26。プラン本体の「調査結果」は要約だけ。判断は維持（Blob は Hot LRS、検索はローカル SQLite）。

## 取り方

料金ページの静的 HTML は金額が `$-` のまま。ブラウザでリージョンを Japan East にし、Blob は冗長 LRS・Flat Namespace、通貨は USD と JPY の両方で表示を読んだ。PostgreSQL は同じリージョンと JPY が残った状態で、表示単位は Month。

照合に Azure Retail Prices API（`https://prices.azure.com/api/retail/prices`、`armRegionName eq 'japaneast'`、`currencyCode` は USD と JPY）を使った。ページ表示と API は、下の表の桁で一致する（円はページが API より 0.0001 円程度大きい箇所がある）。

## Blob（汎用 v2 ブロック Blob、Hot、LRS、東日本）

容量の列順は Premium、Turbo、Hot、Cool、Cold、Archive。操作の列順は Premium、Hot、Cool、Cold、Archive。Hot は次のとおり。

| 項目               | USD             | JPY（ページ）      | 適用                             |
| ------------------ | --------------- | ------------------ | -------------------------------- |
| 容量、最初の 50 TB | 0.020 / GB・月  | 3.1647 円 / GB・月 | 今回の上限はこの段               |
| 容量、次の 450 TB  | 0.0192 / GB・月 | 3.0381 円          | tier 開始 51,200 GB              |
| 容量、500 TB 超    | 0.0184 / GB・月 | 2.9115 円          | tier 開始 512,000 GB             |
| 書き込み           | 0.05 / 1 万回   | 7.9116 円 / 1 万回 |                                  |
| 読み取り操作       | 0.004 / 1 万回  | 0.6330 円 / 1 万回 |                                  |
| Data Retrieval     | Free            | Free               | GB 課金は無い                    |
| Data Write         | Free            | Free               | GB 課金は無い                    |
| 削除操作           | 無料            | 無料               | 「except Delete, which is free」 |

早期削除の最低保持としてページが書くのは Cool 30 日、Cold 90 日、Archive 180 日。Hot は列挙されない。

想定 20 GB の容量は 20 × 3.1647 円 = 63.294 円/月（0.40 USD）。書き込み 1 万回で約 8 円。数百円は超えない。

## PostgreSQL Flexible Server（東日本、JPY、月額表示）

| 項目              | ページ                            | Retail Prices API                                            |
| ----------------- | --------------------------------- | ------------------------------------------------------------ |
| B1ms コンピュート | 3,003.206 円/月（1 vCore、2 GiB） | 0.026 USD/時、4.114 円/時。730 時間で 18.98 USD、3,003.22 円 |
| ストレージ        | 21.836 円/GiB・月                 | 0.138 USD/GB・月、21.8357 円/GB・月                          |
| Batsv2 の 1 vCore | ページの月額表では未確認          | 4.1298 円/時（730 時間で約 3,015 円）。B1ms より安くない     |

ストレージの最小は 32 GiB（[Compute options](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/concepts-compute-storage)、Burstable の Storage size は 32 GiB to 64 TiB）。32 × 21.836 円 = 698.75 円/月。常時起動の下限はコンピュート約 3,003 円にこれを足した約 3,702 円。停止中はコンピュートが止まってもストレージ課金は残る、と料金ページにある。

## さくらオブジェクトストレージ

[公式料金](https://cloud.sakura.ad.jp/products/object-storage/)（税込）。1 バケット月額 495 円に、容量 100 GiB、転送 10 GiB、リクエスト 10 万、オブジェクト 10 万が含まれる。超過は容量 10 GiB ごとに 49.5 円。このデータ量では Azure Hot より高い。

## プラン本文への反映

概要の決定表の Blob 行と検索 DB 行を、二次情報から上の東日本料金に置き換えた。Step 3 は Hot LRS のまま、Step 4 はローカル SQLite のまま。どちらも決定の書き換えはしていない。
