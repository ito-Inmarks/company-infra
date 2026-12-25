# サーバ内の階層

## フロント

```text
/opt/site-admin/                  サーバ全体の操作処理。サイトごとではない
/opt/site-admin/admin/            管理画面の静的ファイル
/opt/site-admin/secrets/admin-basic  管理画面の Basic 認証
/srv/sites/{host}/
  repo/                           Git clone 全体
    .git/
    public_html/                  公開する完成品。`.htaccess` を使う案件はここへ含めて Git 管理する
      .htaccess                   案件の設定。先頭にサーバが Basic 認証を足す
    _wp/                          WP テーマの正本。配信コンテナへはマウントしない
      wp-content/themes/
  compose.yml                     そのサイトの配信コンテナ
  apache.conf                     コンテナ内の Apache 設定
  secrets/
    deploy_key
    deploy_key.pub
    repo
    login_path
    front_port
    with_php
/etc/apache2/company-auth/
  {host}.htpasswd                 そのサイトのコンテナ内 Apache が読む Basic 認証ファイル
/etc/apache2/sites-available/
  {host}.conf                     自動生成する VirtualHost
/var/log/site-admin/
/etc/cron.d/site-watch           外形とディスクの監視
/opt/site-admin/secrets/conoha-api.yml   stg の DNS-01 用
```

`{host}` は本番なら `hoge-site.com`、stg なら `hoge-site.test.hoge.com`。

入口の VirtualHost は、そのサイトのコンテナへ中継します。コンテナへマウントするのは `repo/public_html` だけです。`/srv/sites/{host}/` 全体は公開しません。配信コンテナから出られる先は、そのサイトの WP 待受だけです。案件の `.htaccess` で他へ中継することはできません。

## バックエンド

```text
/opt/wp-agent/                    フロントからの内部受け口。画面なし
/srv/wp/{host}/
  compose.yml
  wp-content/
    themes/
      {theme}/
        functions.php           サイトごとの CPT。正本は案件リポジトリの `_wp`
    plugins/
    uploads/
  active_theme                    有効化しているテーマ名
/srv/db/                          共有 MariaDB
/etc/cron.d/wp-cron
/etc/cron.d/backup-sites
/etc/cron.d/site-watch           ディスクの監視
/opt/wp-agent/smtp.yml
```

## なぜフロントとバックエンドを分けたか

WP は脆弱性が多く、PHP のバージョンアップ保守も続きます。本来は microCMS などの外部サービスを使い、責任をサービス側へ寄せたいと考えています。切り替えられない案件に限り WP を社内で持つため、公開用のフロントと、WP / PHP / DB のバックエンドを分けています。フロントのホストへ PHP は置きません。例外で PHP が必要なサイトだけ、そのサイトのコンテナへ入れます。

## なぜそうしたか

| 配置 | 理由 |
| --- | --- |
| clone 先を `public_html` の外にする | `.git` とソースを公開しない |
| 公開は `public_html` だけ | 完成品以外を見せない。コンテナへも `public_html` だけをマウントする。`_wp` は clone に残るが公開しない |
| テーマの正本を `_wp` にする | テーマ名を案件ごとにでき、Git で差分と履歴を残せる。作成時と入稿前の反映でバックエンドへ載せる |
| 管理処理を `/opt/site-admin` に置く | 公開サイトと操作系を分ける |
| フロントの配信をサイトごとのコンテナにする | 例外の PHP をそのサイトだけに閉じ、ホスト全体へ入れない |
| 配信コンテナの出口をそのサイトの WP だけにする | `.htaccess` や例外 PHP から、別サイトの WP や内部口へ届かないようにする |
| 秘密情報を `secrets/` に置く | Git と `public_html` に鍵を入れない |
| Basic 認証を `public_html/.htaccess` に置く | 管理画面が使えないとき、SFTP でコメントアウトして外せる。SSH やコマンドは使わない。パスワードファイルは Apache が読める `/etc/apache2/company-auth/` に置く |
| Deploy key をホストごとにする | そのサイトの Git だけを読める。clone の前に GitHub へ公開鍵を登録する |
| フロントのホストに WP / PHP を置かない | 公開面の実行環境をホスト全体へ広げない。WP の脆弱性と PHP 保守はバックエンドへ閉じ、例外の PHP はそのサイトのコンテナだけにする |
| WP をサイトごとのコンテナにする | 1 サイトの不具合を隣へ広げにくくする |
| DB は共有し、DB とユーザだけ分ける | サイト数分の DB プロセスでメモリが尽きないようにする |
| `wp-content` をボリュームにする | コンテナ再作成後も画像とテーマを残す |
| CPT を `functions.php` に書く | ファイルを載せるだけで設定でき、AI も読んで編集できる。正本は Git の `_wp` |
| WP 画面からのファイル変更を止める | 入稿用アカウント経由で任意の PHP を置かれにくくする。テーマの反映とプラグインの上げは共通管理画面に寄せる |
| バックエンドに画面を置かない | 操作入口をフロントに一本化する |
