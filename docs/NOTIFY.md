# 通知

基盤の失敗通知も、同じ Chatwork の指定ルームへ送ります。

## API 料金

Chatwork API に、API 専用の追加料金はありません。フリープランを含む各プランで API を利用できます。公式ヘルプでも、フリープランの「API利用」は利用可能とされています。

注意点:

- 組織契約では、管理者への API 利用申請が必要なことがあります
- API トークンに有効期限はなく、そのアカウントの権限で操作できます
- 通知専用アカウントを 1 つ作り、通知先ルームだけに入れるのが安全です
- フリープランはメッセージ閲覧が直近 40 日です。通知の投稿自体はできます

## 何を通知するか

成功は流しません。失敗だけ送ります。

- 証明書の自動更新失敗
- バックアップ失敗
- サイト作成失敗
- `git pull` 失敗
- PHP / WP イメージ載せ替え失敗
- 予約投稿用の wp-cron 失敗

## 設定

1. 通知専用アカウントで API トークンを発行する
2. 通知先ルーム ID を控える
3. サーバへ置く

```text
/opt/site-admin/notify.yml
/opt/site-admin/secrets/chatwork.token
```

```yaml
enabled: false
room_id: "123456789"
token_file: /opt/site-admin/secrets/chatwork.token
```

トークンとルーム ID を入れたら `enabled: true` にします。トークンは Git に入れません。バックエンドのバックアップ通知は `/opt/wp-agent/notify.yml` を使います。

## 手動確認

通知設定の確認用です。日常の画面操作ではありません。

```bash
notify-chatwork --message "[infra] 通知テスト"
```

このコマンドは、設定したルームへ指定メッセージを 1 通送ります。

## 証明書更新

毎日の自動処理です。管理画面の操作ではありません。

```bash
certbot-renew
```

このコマンドは `certbot renew` を実行し、更新したら Apache を再読み込みします。失敗したら Chatwork へ送ります。cron も同じコマンドを使います。

