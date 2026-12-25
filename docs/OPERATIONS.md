# 運用

操作する人は、SSH やコマンドが使えなくても扱える前提です。日常は管理画面、緊急時は SFTP です。

更新には 2 種類あります。記事や見た目の更新と、PHP / WP / 証明書などの基盤更新です。混ぜません。

## サイト作成

社内担当は管理画面で、ホスト名、Git、WP の有無、例外の PHP を指定します。GitHub の private リポジトリでは、先にそのホストの Deploy key 公開鍵を登録します。登録後に、サーバ側の定型処理が clone、`public_html` のマウント、配信コンテナ、Basic 認証、必要なら WP と `/wp/` 中継まで行います。配信コンテナから出られる先は、そのサイトの WP だけです。

作成直後は Basic 認証あり。完了条件は、静的表示、ルート相対パス、`/wp/wp-json/`、uploads、ランダムログイン URL、証明書です。作成処理がこれらを確認し、証明書取得や確認に失敗したら、作成成功にしません。

同じ処理のコマンドと、そのコマンドが行うことは [ADMIN.md](ADMIN.md) の補足にあります。

## コンテンツ更新

| 変更 | 操作 |
| --- | --- |
| ニュース、予約投稿、WP 画像、CPT の入稿 | クライアントが WP で更新。pull 不要。更新後に REST キャッシュを捨てる。予約投稿はサーバ cron が 1 分おきに公開し、そのときキャッシュを捨てる |
| CPT の追加やタイマー設定 | 社内担当が `_wp` のテーマを `main` へ入れ、入稿前にテーマ反映する。フロントの pull とは別。詳細は [CPT.md](CPT.md) |
| HTML / CSS / JS | 担当が `public_html` を `main` に入れる。管理画面で対象ホストを指定して pull する |
| 緊急 | SFTP。事後に Git へ戻す |
| 緊急で Basic 認証を外す | SFTP で `public_html/.htaccess` の認証行をコメントアウトして上げる。コマンドは使わない。事後に戻す |

pull の中身は `git pull --ff-only origin main` だけです。作業ツリーが汚れていれば失敗します。この操作はフロントの公開ファイルだけを更新します。テーマは、入稿前のテーマ反映で `origin/main` の `_wp` をバックエンドへ載せます。コマンドの補足は [ADMIN.md](ADMIN.md) にあります。

クライアントは編集者です。WP 管理画面からコア、プラグイン、テーマは更新しません。WP 画面からファイルを足せると、入稿権限の事故がサーバ上の PHP 追加につながりやすいからです。プラグインが必要な案件は、社内担当が共通管理画面から zip を上げます。

## 基盤更新

実施者は社内担当です。先に stg、問題なければ本番、の順で行います。

### PHP / WordPress

正本は共通イメージです。版は `ansible/inventory/group_vars/all.yml` の `wp_image` に、タグと digest で書きます。

更新手順:

1. stg のバックアップを取る
2. `wp_image` を新しい digest へ上げ、stg へ Ansible を流す
3. stg で `site-admin image-replace` を実行し、各サイトのコンテナを載せ替える
4. REST、uploads、ログイン、予約投稿、プレビューを確認する
5. 問題なければ本番も同じ手順で載せ替える

`wp-content` と uploads はボリュームに残します。コンテナだけ差し替えます。

失敗したら、直前の `wp_image` へ戻してコンテナを作り直します。DB、uploads、themes、plugins は `backup-restore` で戻せます。

頻度の目安:

- セキュリティ修正が出たら速やかに
- それ以外は月 1 回、stg で確認してから本番へ出す

PHP をフロントのホストへ直接入れる運用にはしません。WP の PHP は WP イメージに含めます。例外の公開 PHP は、そのサイトの配信コンテナだけに入れます。

### フロントの配信イメージ

正本は `ansible/inventory/group_vars/all.yml` です。通常サイトは `front_static_image`、例外の PHP サイトは `front_php_image` です。どちらもタグと digest で固定します。

更新手順:

1. stg のバックアップを取る
2. 配信イメージの digest を上げ、stg へ Ansible を流す
3. stg で `site-admin front-image-replace` を実行し、各サイトの配信コンテナを載せ替える
4. 静的表示、`.htaccess`、必要なら PHP と `/wp/` 中継を確認する
5. 問題なければ本番も同じ手順で載せ替える

`public_html` は残し、コンテナだけ差し替えます。失敗したら、直前のイメージ名へ戻してコンテナを作り直します。

### 証明書

TLS 終端はフロントの Apache です。バックエンドの WP 待受はプライベート網の HTTP です。

| 環境 | 対象 | 取得方法 |
| --- | --- | --- |
| stg | `*.test.hoge.com` | DNS-01。ConoHa DNS API で TXT を置き、初回にワイルドカードを取る。証明書名は `test.hoge.com` |
| 本番 | `hoge-site.com` | サイト作成時に取得する |

Basic 認証中でも、`/.well-known/acme-challenge/` は認証除外です。ここを塞ぐと更新できません。

自動更新は `certbot-renew` が行います。更新したら Apache を再読み込みします。失敗したら Chatwork の社内ルームへ通知し、期限切れのまま放置しません。通知の詳細は [NOTIFY.md](NOTIFY.md) を見てください。

stg の初回取得は、`/opt/site-admin/secrets/conoha-api.yml` に API 情報を入れたあと `certbot-issue-stg` を実行します。

確認項目:

- ブラウザで証明書エラーが出ない
- HTTP が HTTPS へ寄る
- `/wp/` 中継が証明書更新後も通る

### OS とミドルウェア

フロントの Apache と Docker、バックエンドの Docker / MariaDB、共通パッケージは Ansible で揃えます。個別サーバへ手でパッケージを足しません。

セキュリティ更新は `unattended-upgrades` を使います。大きな版上げは stg で確認してから本番へ出します。

外形とディスクは `site-watch` が 5 分おきに見ます。フロントは公開 URL、両方のサーバはディスクです。失敗したら Chatwork へ送ります。詳細は [NOTIFY.md](NOTIFY.md) を見てください。

### バックアップとの関係

基盤更新の前に、対象環境のサイト単位バックアップを取ります。置き場はオブジェクトストレージ、保持は 7 日です。

## サイト移管

移管はサイト単位です。渡す一式は、公開フロント、`_wp` のテーマ、そのサイトの DB、uploads です。

CPT を `functions.php` に書くのは、移管でも有利です。プラグイン画面の中だけにある設定と違い、ファイルとして一式に含められます。

相手が WordPress を持てるなら、この一式を渡して入れ直します。相手が WordPress を持てないなら、公開データを `data/static.json` と `data/media/` へ静的化し、フロントがその JSON を読む形へ切り替えます。その場合、タイマーの自動更新は移管時点で止まります。

詳細は [TRANSFER.md](TRANSFER.md) を見てください。

## 公開

本番の Basic 認証を外す通常操作は、公開判断のあと、管理画面で行います。stg は外しません。管理画面が使えないときは、SFTP で `public_html/.htaccess` の認証行をコメントアウトして上げます。SSH や再読み込み用のコマンドは使いません。

## まだ自動化していないもの

- VPS 作成
- プライベートネットワーク
- ムームードメインのネームサーバー変更
- 既存ドメインの MX 移設
- サイト移管の画面操作
- 本番の `admin.hoge.com` の DNS
- オブジェクトストレージの契約と rclone 設定。未設定のあいだバックアップはサーバ内に 7 日残す
- `/opt/wp-agent/smtp.yml` への SMTP 実値。空のあいだ WP メールは送らない
- `ansible/inventory/group_vars/all.yml` への SSH / SFTP 公開鍵。空のあいだ SSH のパスワード認証は切らず、緊急 SFTP には入れない
- `/opt/site-admin/secrets/conoha-api.yml` への ConoHa API 情報。入れたあと `certbot-issue-stg` で stg のワイルドカードを取る
