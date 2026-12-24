# 運用

更新には 2 種類あります。記事や見た目の更新と、PHP / WP / 証明書などの基盤更新です。混ぜません。

## サイト作成

```bash
site-admin create \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git \
  --with-wp
```

作成直後は Basic 認証あり。完了条件は、静的表示、`/assets`、`/wp/wp-json/`、uploads、ランダムログイン URL、証明書です。証明書取得に失敗したら、作成成功にしません。

## コンテンツ更新

| 変更 | 操作 |
| --- | --- |
| ニュース、予約投稿、WP 画像 | クライアントが WP で更新。pull 不要 |
| HTML / CSS / JS | 担当が `public_html` を `main` に入れる。`site-admin pull --host ...` |
| 緊急 | SFTP。事後に Git へ戻す |

`site-admin pull` は `git pull --ff-only origin main` だけです。作業ツリーが汚れていれば失敗します。

クライアントは編集者です。WP 管理画面からコア、プラグイン、テーマは更新しません。

## 基盤更新

実施者は社内担当です。先に stg、問題なければ本番、の順で行います。

### PHP / WordPress

正本は共通イメージです。版は `ansible/inventory/group_vars/all.yml` の `wp_image` に書きます。現在値は `wordpress:6.7-php8.3-apache` です。

更新手順:

1. stg のバックアップを取る
2. `wp_image` を新しいタグへ上げる
3. stg バックエンドの各サイトで、新しいイメージのコンテナへ載せ替える
4. REST、uploads、ログイン、予約投稿、プレビューを確認する
5. 問題なければ本番も同じ手順で載せ替える

`wp-content` と uploads はボリュームに残します。コンテナだけ差し替えます。

失敗したら、直前の `wp_image` へ戻してコンテナを作り直します。DB と uploads はバックアップから戻せます。

頻度の目安:

- セキュリティ修正が出たら速やかに
- それ以外は月 1 回、stg で確認してから本番へ出す

PHP だけをホストへ直接上げる運用にはしません。PHP は WP イメージに含めます。

### 証明書

TLS 終端はフロントの Apache です。バックエンドの WP 待受はプライベート網の HTTP です。

| 環境 | 対象 | 取得方法 |
| --- | --- | --- |
| stg | `*.test.hoge.com` | DNS-01。初回にワイルドカードを取る |
| 本番 | `hoge-site.com` | サイト作成時に取得する |

Basic 認証中でも、`/.well-known/acme-challenge/` は認証除外です。ここを塞ぐと更新できません。

自動更新は `certbot-renew` が行います。失敗したら Chatwork の社内ルームへ通知し、期限切れのまま放置しません。通知の詳細は [NOTIFY.md](NOTIFY.md) を見てください。

確認項目:

- ブラウザで証明書エラーが出ない
- HTTP が HTTPS へ寄る
- `/wp/` 中継が証明書更新後も通る

### OS とミドルウェア

フロントの Apache、バックエンドの Docker / MariaDB、共通パッケージは Ansible で揃えます。個別サーバへ手でパッケージを足しません。

セキュリティ更新は `unattended-upgrades` を使います。大きな版上げは stg で確認してから本番へ出します。

### バックアップとの関係

基盤更新の前に、対象環境のサイト単位バックアップを取ります。置き場はオブジェクトストレージ、保持は 7 日です。

## 公開

本番の Basic 認証を外す操作は、公開判断のあとです。stg は外しません。

## まだ自動化していないもの

- VPS 作成
- プライベートネットワーク
- ムームードメインのネームサーバー変更
- 既存ドメインの MX 移設
- 証明書の初回取得
- `wp_image` 更新後の一括載せ替えコマンド
