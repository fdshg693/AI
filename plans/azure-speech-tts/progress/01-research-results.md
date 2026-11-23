# Step1 調査結果の詳細

調査日: 2026-11-23。調べ方は `web-lookup` の `ms`（Microsoft Learn）を主に、料金ページ・PyPI・Q&A は `tav`、Terraform は `ctx`（Context7 の `/hashicorp/terraform-provider-azurerm`）。要約と後続ステップへの反映は [../01-research-azure-speech.md](../01-research-azure-speech.md) の「調査結果」。

## TTS の REST API

出典: <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech>

- 合成: `POST https://{region}.tts.speech.microsoft.com/cognitiveservices/v1`。`southeastasia`・`japaneast` ともに一覧にある。
- 認証: `Ocp-Apim-Subscription-Key: <key>` をそのまま付けられる（STS トークンへの交換は不要）。`Authorization: Bearer` は STS トークン（10 分有効、`https://{name}.cognitiveservices.azure.com/sts/v1.0/issueToken`、custom subdomain が必要）か Entra ID（`aad#<resourceId>#<token>`）。Bearer トークンは発行したホストにしか効かない。キーはどのエンドポイント形式にも効く。
- 必須ヘッダー: `Content-Type: application/ssml+xml`、`X-Microsoft-OutputFormat`、`User-Agent`（255 文字未満）。
- 出力形式（抜粋）:
  - mp3（すべて固定ビットレート）: `audio-24khz-48kbitrate-mono-mp3`・`audio-24khz-96kbitrate-mono-mp3`・`audio-24khz-160kbitrate-mono-mp3`・`audio-48khz-96kbitrate-mono-mp3`・`audio-48khz-192kbitrate-mono-mp3`
  - wav（ヘッダー付き）: `riff-24khz-16bit-mono-pcm`・`riff-48khz-16bit-mono-pcm` など。ヘッダー無しの `raw-24khz-16bit-mono-pcm` もある
  - 標準の声は 24kHz と 48kHz のモデルを持ち、48kHz の形式を選ぶと 48kHz モデルが使われる
- 音声の長さが 10 分を超えると 10 分で切り捨てられる（エラーにはならない）。
- ステータス: 400（パラメーター不正、長すぎるヘッダー）、401、415（Content-Type 誤り）、429（クォータ・レート超過）、502、503。ドキュメントに 429 の `Retry-After` の記載は無い。
- 声の一覧: `GET https://{region}.tts.speech.microsoft.com/cognitiveservices/voices/list`（またはリソースのエンドポイント `https://{name}.cognitiveservices.azure.com/tts/cognitiveservices/voices/list`）。項目は `Name`・`DisplayName`・`LocalName`・`ShortName`・`Gender`・`Locale`・`LocaleName`・`StyleList`・`RolePlayList`・`SecondaryLocaleList`・`SampleRateHertz`・`VoiceType`・`Status`・`WordsPerMinute`。

## 上限

出典: <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits>

| 項目                                            | F0                     | S0                                                                     |
| ----------------------------------------------- | ---------------------- | ---------------------------------------------------------------------- |
| リアルタイム TTS のトランザクション             | 20 / 60 秒（変更不可） | 30 TPS（既定。1,000 まで申請可）                                       |
| 1 リクエストの音声の長さ                        | 10 分                  | 10 分                                                                  |
| SSML 内の異なる `<voice>`・`<audio>` タグの合計 | 50                     | 50                                                                     |
| バッチ合成                                      | 使えない               | 100 リクエスト / 10 秒、1 ジョブ 10,000 入力                           |
| fast transcription                              | Not applicable         | 600 リクエスト / 分（batch と共有）、500MB 未満・5 時間未満 / ファイル |
| batch transcription                             | 使えない               | 同上、話者分離ありは 240 分 / ファイル                                 |

- 標準の声の 429 は、多くがクォータではなく、そのリージョンでのその声のバックエンド容量不足が原因。リトライで扱うのが推奨（1-2-4-4 分の間隔の例がある）。
- バッチ合成（非同期ジョブ）は、10 分を超える 1 本の音声を作るためのもの。今回は台本を行の境界で分けてリアルタイム合成すれば足りる。HD 音声はリアルタイム合成だけで、バッチ合成に対応しない。

## 日本語の声

出典: <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts>

| 種類                          | 声                                                                                                                                                              | スタイル                                    |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| Standard                      | `ja-JP-NanamiNeural`（女）                                                                                                                                      | `chat`・`cheerful`・`customerservice`       |
| Standard                      | `ja-JP-KeitaNeural`（男）・`ja-JP-AoiNeural`（女）・`ja-JP-DaichiNeural`（男）・`ja-JP-MayuNeural`（女）・`ja-JP-NaokiNeural`（男）・`ja-JP-ShioriNeural`（女） | なし                                        |
| Multilingual（プレビュー）    | `ja-JP-MasaruMultilingualNeural`（男）                                                                                                                          | なし                                        |
| Neural HD                     | `ja-JP-Nanami:DragonHDLatestNeural`（女）・`ja-JP-Masaru:DragonHDLatestNeural`（男）                                                                            | DragonHD はスタイル指定なし（文脈から自動） |
| Neural HD Flash（プレビュー） | `ja-JP-Haruto:MAI-Voice-2-Flash`（男）・`ja-JP-Sakura:MAI-Voice-2-Flash`（女）                                                                                  | なし                                        |

- ロール（`role`）に対応する ja-JP の声は無い。
- DragonHDOmni（`<声>:DragonHDOmniLatestNeural`）は「リリース済みの全声」を含む 700 以上の声。ja-JP の声もこの形式で呼べる見込み（実機の声一覧で確認する）。
- multilingual の声（`MultilingualNeural`・`DragonHDLatestNeural`・`DragonHDOmniLatestNeural`）は入力テキストの言語を自動判定する。日本語を確実に読ませるには、ja-JP の声を使い `xml:lang="ja-JP"` を揃える。
- multi-talker（`<mstts:dialog>`／`<mstts:turn speaker="...">`）は `en-US-MultiTalker-Ava-Andrew:DragonHDLatestNeural` だけで、en-US の内容だけ。ja-JP では使えない。

## HD 音声

出典: <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices>、<https://learn.microsoft.com/en-us/azure/ai-services/speech-service/regions>

- リージョン（TTS タブの HD voices 列）: `canadacentral`・`centralindia`・`eastus`・`eastus2`・`francecentral`・`southeastasia`・`swedencentral`・`westeurope`・`westus2`。`japaneast`・`japanwest` には無い。
- SSML の対応（抜粋）:

| 要素                              | DragonHD   | DragonHDOmni                      |
| --------------------------------- | ---------- | --------------------------------- |
| `mstts:express-as`                | ×          | ○（スタイルは英語の内容のみ有効） |
| `prosody`（速さ・高さ）           | ×          | ×                                 |
| `break`                           | ○          | ×                                 |
| `mstts:silence`                   | ×          | ×                                 |
| `phoneme`                         | ○          | ×                                 |
| `lexicon`                         | alias のみ | alias のみ                        |
| `say-as`・`sub`・`p`・`s`・`lang` | ○          | ○                                 |

- `<voice parameters="temperature=0.8">` でばらつきを調整できる（DragonHD の既定 1.0、Omni の既定 0.7）。Omni は `top_p`・`top_k`・`cfg_scale`（速さにも影響）も持つ。
- 角括弧の段落外タグ（`[laughter]` など）は Omni で全言語に効く（paralinguistics）。
- 料金は Neural と別単価（Neural HD は高い）。料金ページの価格は JS 描画で取得できず、Neural の約 $15 / 100 万文字は quotas ページの記述から。

## 料金・課金

出典: <https://azure.microsoft.com/en-us/pricing/details/speech/>、<https://learn.microsoft.com/azure/ai-services/speech-service/text-to-speech#billable-characters>

- F0: STT リアルタイム 5 時間 / 月（batch は対象外）、TTS Neural 50 万文字 / 月、翻訳 5 時間 / 月。HD の無料枠の記載は無い。
- F0 は上限を超えても課金されず、429 などで止まる（Microsoft Q&A の回答）。S0 は従量課金。
- 課金文字数: SSML の `<speak>`・`<voice>` 以外のマークアップ（`express-as`・`break`・`prosody` など）も数える。空白・句読点も数える。**漢字は 1 字を 2 文字として数える**。声と言語が合わず音声が出なくても課金される。
- F0 が 1 サブスクリプションに 1 つまでかは、公式の一次情報で確認できなかった（S0 で始めることにしたため不要）。

## リソース（Terraform・削除）

出典: Context7 `/hashicorp/terraform-provider-azurerm`（`cognitive_account.html.markdown`・`features-block.html.markdown`）、<https://learn.microsoft.com/en-us/azure/ai-services/recover-purge-resources>

- `azurerm_cognitive_account`: `kind = "SpeechServices"`（Required）、`sku_name`（`F0`／`S0`）、`custom_subdomain_name`（作成後に足せるが、一度設定すると変更でリソースが作り直しになる。無いと Entra ID 認証・Private Endpoint が使えない）、`local_auth_enabled`（キー認証。既定 true）。
- `primary_access_key`・`secondary_access_key` は属性としてエクスポートされる → **ローカル state にキーが平文で入る**。state は gitignore 必須。
- provider の `features { cognitive_account { purge_soft_delete_on_destroy = true } }` が既定 true で、`terraform destroy` 時にプロバイダが purge まで行う。
- 削除後は 48 時間同じ名前で作れない（purge すれば作れる）。purge には `Microsoft.CognitiveServices/locations/resourceGroups/deletedAccounts/delete` 権限（Contributor ならサブスクリプション スコープ）が要る。

## STT との共通性

出典: <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/fast-transcription-create>

- fast transcription: `POST https://{name}.cognitiveservices.azure.com/speechtotext/transcriptions:transcribe?api-version=2025-10-15`、multipart/form-data（`audio` と `definition` の JSON）、`Ocp-Apim-Subscription-Key` で同じキー。同期で結果が返る。
- `definition` の `"diarization": {"maxSpeakers": 2, "enabled": true}` で話者分離。`locales` に `ja-JP`。ja-JP は fast transcription 対応、multilingual モデルの対応言語にも入っている。
- batch transcription は非同期（Blob 経由）。F0 では使えない。
- `southeastasia`・`japaneast` ともに real-time・fast・batch transcription に対応。
- CLI の設定は `key`・`region` の 2 つで TTS と STT の両方を賄える。STT をリソースのエンドポイント（custom subdomain）で呼ぶ場合に備え、任意の `endpoint` を足せる形にする。

## Python 実装

- `azure-cognitiveservices-speech` 1.53.1（2026-11-15）は macOS arm64・x86_64、Windows amd64・arm64、Linux の wheel がある（PyPI）。
- SDK でしか使えないのは、イベント（word boundary・viseme）・ストリーミング再生・WebSocket など。ファイルに書き出す今回の範囲では不要。REST（`httpx`）で足りる。
- 連結の方式:
  - Azure の mp3 形式はすべて固定ビットレート（CBR）。CBR の mp3 はフレーム単位でそのまま連結しても再生でき、長さもビットレートから計算される。ただし先頭に Xing/Info ヘッダーや ID3 タグが入っていると、連結後の長さ表示が最初の断片の長さになる（lyncd.com・hydrogenaudio の事例）。Azure の出力にそれらが付くかは実機で確認する。
  - wav は `wave` 標準ライブラリで同じ形式（`riff-24khz-16bit-mono-pcm`）の断片をつなげる。
