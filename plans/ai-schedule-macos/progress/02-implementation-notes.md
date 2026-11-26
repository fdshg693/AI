# 02 LaunchAgent アダプターの実装と検証

## 完了記録

- 日次・複数曜日の週次・周期の plist を生成する。ユーザーの GUI ドメインと登録元 plist を照合し、作成・更新・修復・削除の判定を dry-run と実同期で共用する。実同期はファイルロックで直列化し、解除後にサービスの不在を確認してから plist を変更する。登録失敗後は残った plist から再同期できる。
- LaunchAgent 用の SIGTERM 処理を共通ランナーに追加した。子の起動中に SIGTERM が届いた場合も、生成されたプロセスグループを終了して直接の子を回収する。
- macOS 上で ai-schedule、issue-agent、claude-docker のテストを実行した。157 件成功、4 件スキップ。LaunchAgent の登録操作は置き換え、実プロセスで SIGTERM と子孫の終了を検証した。生成した週次 plist は macOS の `plutil -lint` でも検証した。Ruff とプランの厳格 lint は成功した。
- Apple が公開した launchd では `StartInterval` が `UINT32_MAX` 秒を超えると無視されるため、登録前の検証で同じ上限を採用した。CLI が使う内部オプションとアダプターの呼び出し方は 03 に記載した。CLI からの起動・同期と実際の LaunchAgent 発火の検証は 03・04 に残る。[Apple の公開実装](https://github.com/apple-oss-distributions/launchd/blob/main/src/core.c#L2823-L2833)
