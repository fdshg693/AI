---
type: Plan Step
status: implementing-done
---

# Step1: Azure AI Speech の事前調査

> [00-overview.md](00-overview.md) の続き。このステップではコードを書かない。

## やること

- TTS を REST API で呼ぶための仕様（エンドポイント・認証・出力形式・上限）を確定する。
- 対話文を自然にするための手段（日本語の声の一覧、スタイル、HD 音声、multi-talker）と、その料金・リージョンの制約を整理する。
- 将来の音声認識が同じリソース・同じ認証・同じ CLI 設定で使えることを確認する。
- 結果は「要約＋参照 URL」としてこのファイルの「調査結果」に書き、Step2〜4 の本文へ反映する。

## 調査観点

調べ方は `web-lookup` スキルの `ms` 系統（Microsoft Learn）を使う。足りなければ `tav`。Python の実装例は `grep` 系統。

### TTS の REST API

- `POST https://{region}.tts.speech.microsoft.com/cognitiveservices/v1` のヘッダー（`Ocp-Apim-Subscription-Key` か、キーからトークンを取る方式か）、`X-Microsoft-OutputFormat` の値（mp3 / riff-pcm のサンプルレート）、`User-Agent` の要否
- 声の一覧 API（`/cognitiveservices/voices/list`）のレスポンス項目（`ShortName`・`Locale`・`Gender`・`StyleList`・`RolePlayList`・`VoiceType` など）
- 上限: 1 リクエストあたりの音声の長さ（リアルタイム合成で 10 分？）、SSML 内の `<voice>` 要素の数、文字数、リクエストレート（F0 と S0）
- エラー時のステータス（400 の SSML エラー、429 のレート超過）と、レスポンスに理由が入るか。429 に `Retry-After` が付くか（リトライの方針を決めるため）
- 長い台本向けのバッチ合成 API（batch synthesis）を使うべき規模かどうか

### 対話の表現

- ja-JP の Neural 音声の一覧と、それぞれのスタイル（`mstts:express-as` の `style`・`styledegree`）・ロール（`role`）の対応
- HD 音声（DragonHD・DragonHDOmni）の ja-JP 対応、SSML 機能の制約（スタイル・prosody が効くか）、使えるリージョン、料金（Neural との差）、F0 で使えるか
- multi-talker（`<mstts:dialog>` などの対話用の書き方）が ja-JP で使えるか
- 多言語音声（multilingual）を日本語で使うときの注意
- 読みの指定: `<phoneme>`（ja-JP で使える alphabet）、カスタム辞書（lexicon）の要否
- 話者の間の間合い: `<break>`・`mstts:silence` の使い方

### 料金・リソース

- F0 の無料枠（Neural の文字数／月、STT の時間／月）、S0 の単価、HD 音声の単価
- F0 はサブスクリプションごとに 1 つだけという制約が今もあるか
- リージョンの選び方（`japaneast` で Neural・HD・STT が揃うか）
- Terraform の `azurerm_cognitive_account`（`kind = "SpeechServices"`）の必須項目、`local_auth_enabled`（キー認証を無効にしない）、`custom_subdomain_name`
- 削除後の soft delete の期間、その間に名前と F0 の枠が使えなくなるか、`az cognitiveservices account purge` の手順
- Entra ID 認証（トークン）の手順。今回はキー認証で始め、後から足せる形にできるか

### 将来の STT との共通性

- fast transcription（REST、同期）と batch transcription の違い、話者分離（diarization）の対応言語に ja-JP が入っているか
- STT のエンドポイント（`{region}.api.cognitive.microsoft.com` など）と、TTS と同じキー・同じリージョン設定で呼べるか
- 必要な設定値（キー・リージョン・エンドポイント）を CLI 設定にどう持てば TTS と STT で共有できるか

### Python 実装

- REST を `httpx` で呼ぶ場合と、`azure-cognitiveservices-speech`（SDK）の macOS arm64・Windows の wheel の有無を比べ、SDK でないと使えない機能が今回の範囲にあるか
- 分割合成した音声をつなぐ方法を、ffmpeg を必須にしない 2 案から選ぶ: (a) mp3 の出力をそのまま連結して再生・長さの表示に問題が無いか、(b) `dialogue` の出力は wav だけにして `wave` でつなぐ。wav から mp3 への変換は標準ライブラリではできない（`audioop` も 3.13 で削除済み）ので選択肢に入れない

## 調査結果（後続ステップから参照する）

- **REST で足りる**: 合成は `POST https://{region}.tts.speech.microsoft.com/cognitiveservices/v1`、声の一覧は `GET .../cognitiveservices/voices/list`。`Ocp-Apim-Subscription-Key` にキーをそのまま付けられる。必須ヘッダーは `Content-Type: application/ssml+xml`・`X-Microsoft-OutputFormat`・`User-Agent`。SDK（1.53.1、macOS arm64・Windows の wheel あり）でしか使えないのはイベントやストリーミングだけで、今回は不要 — 参照: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech
- **出力形式**: mp3 は `audio-24khz-96kbitrate-mono-mp3` など固定ビットレートのみ。wav は `riff-24khz-16bit-mono-pcm`（48kHz もある）。
- **上限**: 1 リクエストの音声は 10 分（超えると黙って切り捨て）、SSML 内の異なる `<voice>`・`<audio>` は合計 50。S0 は 30 TPS、F0 は 20 回 / 60 秒。429 は容量不足でも返るのでリトライ必須。`Retry-After` の記載は無い。バッチ合成は不要（HD は非対応でもある） — 参照: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits
- **日本語の声**: Standard は 7 声で、スタイル付きは `ja-JP-NanamiNeural`（`chat`・`cheerful`・`customerservice`）だけ。ロール対応の声は無い。HD は `ja-JP-Nanami:DragonHDLatestNeural`・`ja-JP-Masaru:DragonHDLatestNeural`（＋DragonHDOmni 形式）。multi-talker（`<mstts:dialog>`）は en-US のみで ja-JP では使えない — 参照: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts
- **HD 音声の制約**: `japaneast` では使えず、`southeastasia`・`eastus` などのみ。DragonHD は `express-as`・`prosody` 不可（`break` 可）。DragonHDOmni は `express-as` 可（スタイルは英語の内容だけ有効）、`prosody`・`break` 不可 — 参照: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices
- **料金**: F0 は TTS Neural 50 万文字 / 月・STT リアルタイム 5 時間 / 月で、超えても課金されず止まる。F0 では fast / batch transcription が使えない。課金文字数はマークアップ（`<speak>`・`<voice>` 以外）を含み、**漢字は 1 字 2 文字**。HD は Neural より高い別単価。
- **リソース**: `azurerm_cognitive_account`（`kind = "SpeechServices"`）。`custom_subdomain_name` は後付けで作り直しになるので最初から付ける。キーが state に平文で入る。provider の `purge_soft_delete_on_destroy` が既定 true で、`terraform destroy` だけで purge まで行われる。削除後 48 時間は同名不可。
- **STT**: fast transcription は `POST https://{name}.cognitiveservices.azure.com/speechtotext/transcriptions:transcribe?api-version=2025-10-15`（multipart）。同じキーで呼べ、`diarization` で話者分離、ja-JP 対応。設定は `key`・`region`（＋任意の `endpoint`）で TTS と共有できる — 参照: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/fast-transcription-create
- **連結**: Azure の mp3 は CBR なのでフレームのまま連結できる見込み。先頭に Xing/ID3 が付くと長さ表示が狂うので、実機の出力で確認してから採否を決める（wav は `wave` で確実につなげる）。
- **ユーザー確認（2026-11-23）**: リージョンは `southeastasia`（HD を使えるようにするため）、価格レベルは最初から `S0`（HD と fast transcription を確実に使うため）。

> 上記は要約。出力形式・声・HD の SSML 対応表・料金の詳細は [progress/01-research-results.md](progress/01-research-results.md) に整理した。Step2〜4 のプラン本文は調査結果で更新済みであり、後続の実装者は progress を引継ぎとして読み直す必要はない。

## 進め方

- **実行主体**: Web 調査はメインエージェントが行う（要約を後続ステップの前提にするため）。読んだページの全文はこのファイルに書かず、詳細は `progress/01-research-results.md` に分ける。
- **TODO化**: ステップ全体を 1 項目。調査結果を書き、Step2〜4 の本文を更新してから完了にする。HD 音声の可否などで「主要な決定事項」が変わる場合は、確定前にユーザーへ確認する。
