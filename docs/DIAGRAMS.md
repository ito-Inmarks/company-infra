# 構成図

これまでの決定を図にまとめたものです。通常の訪問者が見るのは本番だけです。stg は社内確認とクライアント確認用で、Basic 認証の内側に閉じます。

フロントと WP を分けている理由は、WP は脆弱性が多く、PHP 更新の保守も続きます。本来は microCMS のような外部サービスへ任せたいところです。切り替えられない案件に限り、WP をバックエンドへ隔離しています。WP を積極採用したいわけではありません。

## 1. 全体構成

```mermaid
flowchart TB
  subgraph dns [DNS]
    mumu["ムームードメイン<br/>ドメイン登録"]
    conohaDns["ConoHa DNS"]
    mumu --> conohaDns
  end

  subgraph actors [利用者]
    visitor["通常の訪問者"]
    client["クライアント<br/>WP編集者"]
    staff["社内担当<br/>許可IP"]
  end

  subgraph prod [本番]
    prodFront["フロント VPS<br/>入口 Apache / 配信コンテナ / 管理画面"]
    prodBack["バックエンド VPS<br/>サイトごとの WP<br/>共有 MariaDB"]
    prodFront -->|"プライベート網<br/>/wp/ 中継"| prodBack
  end

  subgraph stg [ステージング]
    stgFront["フロント VPS"]
    stgBack["バックエンド VPS"]
    stgFront -->|"プライベート網<br/>/wp/ 中継"| stgBack
  end

  mail["ConoHa メールサーバー"]
  backup["オブジェクトストレージ"]
  git["GitHub main<br/>public_html 完成品"]

  conohaDns -->|"hoge-site.com"| prodFront
  conohaDns -->|"*.test.hoge.com"| stgFront
  visitor --> prodFront
  client -->|"公開サイト"| prodFront
  client -->|"ランダムなログインURL"| prodFront
  client -->|"確認用"| stgFront
  staff --> prodFront
  staff --> stgFront
  git -->|"pull のみ"| prodFront
  git -->|"pull のみ"| stgFront
  prodBack --> mail
  stgBack --> mail
  prodBack --> backup
  stgBack --> backup
```

## 2. 誰がどこを見るか

```mermaid
flowchart LR
  visitor["通常の訪問者"]
  client["クライアント"]
  staff["社内担当"]

  prod["本番サイト<br/>hoge-site.com"]
  wp["WP入稿<br/>ランダムURL"]
  stg["stg<br/>hoge-site.test.hoge.com"]
  admin["サイト作成 / pull<br/>社内の操作"]

  visitor --> prod
  client --> prod
  client --> wp
  client --> stg
  staff --> admin
  staff --> stg
  staff --> prod
```

クライアントも本番サイトを見ます。通常の訪問者とクライアントは、stg を一般公開としては見ません。管理操作、バックエンド、DB は社内だけです。

## 3. 本番の公開と API 中継

```mermaid
flowchart LR
  visitor["通常の訪問者"]
  client["クライアント"]
  apache["本番フロントの入口 Apache"]
  front["対象サイトの配信コンテナ"]
  files["public_html"]
  wp["対象サイトの WP"]
  db["そのサイト専用 DB"]

  visitor -->|"https://hoge-site.com/<br/>/assets"| apache
  visitor -->|"/wp/wp-json/<br/>/wp/wp-content/uploads/"| apache
  client -->|"ランダムなログインURL"| apache
  apache -->|"サイトの中身"| front
  front -->|"マウントした public_html"| files
  front -->|"キャッシュが無ければ VPC 内のみ"| wp
  wp --> db
```

通常の訪問者が使う WP 側の入口は、公開記事の JSON と画像だけです。ログイン URL はクライアント入稿用で、訪問者向けの導線には出しません。ニュース更新後の pull は不要です。

## 4. VirtualHost の振り分け

```mermaid
flowchart TB
  req["hoge-site.com へのアクセス"]
  vhost["hoge-site.com.conf"]
  front["そのサイトの配信コンテナ"]
  static["/srv/sites/hoge-site.com/repo/public_html"]
  wp["バックエンドの対象 WP"]

  req --> vhost
  vhost --> front
  front -->|"/ や /assets/"| static
  front -->|"/wp/ そのサイトの WP だけ"| wp
```

`/srv/sites/hoge-site.com/` 全体は公開しません。コンテナへマウントするのは `public_html` だけです。`.git`、ソース、鍵はマウントしません。Basic 認証のパスワードファイルは `/etc/apache2/company-auth/` です。

## 5. サイト作成

```mermaid
flowchart TB
  owner["各担当<br/>手元でビルド"]
  repo["GitHub main"]
  admin["サイト作成"]
  key["ホスト用 Deploy key を作る"]
  register["GitHub へ公開鍵を登録"]
  clone["clone"]
  mount["public_html だけをコンテナへマウント"]
  check{"WP を作る?"}
  wpcreate["wp-agent へ作成指示"]
  proxy["/wp/ 中継を追加"]
  basic["Basic 認証"]
  done["REST / uploads / ログインURL を確認"]

  owner --> repo --> admin --> key --> register --> clone --> mount --> check
  check -->|"いいえ"| basic
  check -->|"はい"| wpcreate --> proxy --> basic
  basic --> done
```

Deploy key はホストごとです。公開鍵を GitHub へ登録するまで clone しません。

## 6. フロントの階層

```text
/opt/site-admin/                  サーバ全体の操作。サイトごとではない
/srv/sites/{host}/
  repo/                           Git clone 全体
    .git/
    public_html/                  公開する完成品
      assets/
      .htaccess
    _wp/                          WP テーマの正本。公開しない
  compose.yml                     そのサイトの配信コンテナ
  apache.conf
  secrets/
    deploy_key
    deploy_key.pub
    login_path
    front_port
/etc/apache2/company-auth/{host}.htpasswd
/etc/apache2/sites-available/{host}.conf
```

`{host}` は本番なら `hoge-site.com`、stg なら `hoge-site.test.hoge.com`。

## 7. バックエンドの階層

```text
/opt/wp-agent/                    画面なしの内部受け口
/srv/wp/{host}/
  compose.yml
  wp-content/
    themes/
      {theme}/
        functions.php
    uploads/
/srv/db/                          共有 MariaDB
/etc/cron.d/wp-cron
```

## 8. URL

```text
本番  https://hoge-site.com/
      https://hoge-site.com/assets/...
      https://hoge-site.com/wp/...

stg   https://hoge-site.test.hoge.com/
      https://hoge-site.test.hoge.com/assets/...
      https://hoge-site.test.hoge.com/wp/...
```

stg の DNS は初回だけ `*.test.hoge.com` を stg フロントへ向けます。本番も stg も、ルート相対パス（`/` で始まる指定）が使えます。
