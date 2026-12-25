# サーバ内の階層

## フロント

```text
/opt/site-admin/                  サーバ全体の操作処理。サイトごとではない
/srv/sites/{host}/
  repo/                           Git clone 全体
    .git/
    public_html/                  公開する完成品。`.htaccess` を使う案件はここへ含めて Git 管理する
      .htaccess                   案件の設定。先頭にサーバが Basic 認証を足す
  secrets/
    deploy_key
    deploy_key.pub
    repo
    login_path
/etc/apache2/company-auth/
  {host}.htpasswd                 Apache が読む Basic 認証ファイル
/etc/apache2/sites-available/
  {host}.conf                     自動生成する VirtualHost
/var/log/site-admin/
/opt/site-admin/secrets/conoha-api.yml   stg の DNS-01 用
```

`{host}` は本番なら `hoge-site.com`、stg なら `hoge-site.test.hoge.com`。

VirtualHost の DocumentRoot は `repo/public_html` だけです。`/srv/sites/{host}/` 全体は公開しません。

## バックエンド

```text
/opt/wp-agent/                    フロントからの内部受け口。画面なし
/srv/wp/{host}/
  compose.yml
  wp-content/
    themes/
      company-headless/
        functions.php           サイトごとの CPT。プラグインでは持たない
    plugins/
    uploads/
/srv/db/                          共有 MariaDB
/etc/cron.d/wp-cron
/etc/cron.d/backup-sites
/opt/wp-agent/smtp.yml
```

## なぜフロントとバックエンドを分けたか

WP は脆弱性が多く、PHP のバージョンアップ保守も続きます。本来は microCMS などの外部サービスを使い、責任をサービス側へ寄せたいと考えています。切り替えられない案件に限り WP を社内で持つため、公開用の静的フロントと、WP / PHP / DB のバックエンドを分けています。フロントには PHP を置きません。

## なぜそうしたか

| 配置 | 理由 |
| --- | --- |
| clone 先を `public_html` の外にする | `.git` とソースを公開しない |
| 公開は `public_html` だけ | 完成品以外を見せない |
| 管理処理を `/opt/site-admin` に置く | 公開サイトと操作系を分ける |
| 秘密情報を `secrets/` に置く | Git と `public_html` に鍵を入れない |
| Basic 認証を `public_html/.htaccess` に置く | 管理画面が使えないとき、SFTP でコメントアウトして外せる。SSH やコマンドは使わない。パスワードファイルは Apache が読める `/etc/apache2/company-auth/` に置く |
| Deploy key をホストごとにする | そのサイトの Git だけを読める。clone の前に GitHub へ公開鍵を登録する |
| フロントに WP / PHP を置かない | 公開面を静的ファイルだけにし、WP の脆弱性と PHP 保守をバックエンドへ閉じる |
| WP をサイトごとのコンテナにする | 1 サイトの不具合を隣へ広げにくくする |
| DB は共有し、DB とユーザだけ分ける | サイト数分の DB プロセスでメモリが尽きないようにする |
| `wp-content` をボリュームにする | コンテナ再作成後も画像とテーマを残す |
| CPT を `functions.php` に書く | ファイルを上げるだけで設定でき、AI も読んで編集できる。Git で差分と履歴も残せる |
| WP 画面からのファイル変更を止める | 入稿用アカウント経由で任意の PHP を置かれにくくする。プラグインとテーマの上げは共通管理画面に寄せる |
| バックエンドに画面を置かない | 操作入口をフロントに一本化する |
