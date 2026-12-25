# company-infra

社内サイト共通のサーバ基盤です。案件リポジトリとは分けて管理します。

対象は ConoHa VPS 3.0 です。本番 2 台、stg 2 台。1 サイト 1 サーバにはしません。

## 何をするか

- フロント: 入口の Apache、サイトごとの配信コンテナ、`/wp/` 中継、社内管理の裏側処理
- バックエンド: サイトごとの WP コンテナ、共有 MariaDB
- サイト作成、`git pull`、テーマ反映を定型処理にする

WP は脆弱性が多く、PHP 保守も続くため、本来は microCMS のような外部サービスへ寄せる方がよいと考えています。切り替えられない案件に限り、WP をバックエンドへ隔離しています。詳細は [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) を見てください。

サイト作成、pull、テーマ反映は管理画面から行います。stg は `https://admin.test.hoge.com/`、本番は `https://admin.hoge.com/` です。緊急時は SFTP です。コマンドは、同じ処理の中身を確認するための補足です。

## ディレクトリ

```text
ansible/          サーバの中身を揃える
templates/        Apache / WP / cron の型
admin/            管理画面の静的ファイル
bin/site-admin    サイト作成・pull・WP 作成
docs/             構成、階層、運用
examples/local/   手元確認用
```

詳細は次を見てください。

- 図のまとめ: [docs/DIAGRAMS.md](docs/DIAGRAMS.md)
- 構成: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- 階層と理由: [docs/DIRECTORY.md](docs/DIRECTORY.md)
- 管理画面の操作と、コマンドの補足: [docs/ADMIN.md](docs/ADMIN.md)
- 運用、PHP / WP / 証明書の更新: [docs/OPERATIONS.md](docs/OPERATIONS.md)
- CPT とタイマー機能: [docs/CPT.md](docs/CPT.md)
- サイト移管: [docs/TRANSFER.md](docs/TRANSFER.md)
- REST キャッシュ: [docs/CACHE.md](docs/CACHE.md)
- Chatwork 通知: [docs/NOTIFY.md](docs/NOTIFY.md)

## 最初の使い方

1. `ansible/inventory/stg.example.yml` をコピーして実 IP を書く
2. `ansible/inventory/group_vars/all.yml` の `ssh_admin_keys` と `sftp_keys` は空のまま。VPS 設定を触る人と、緊急 SFTP をする人の公開鍵が決まってから書く
3. stg のフロントとバックエンドへ Ansible を流す
4. stg は ConoHa API 情報を置き、`*.test.hoge.com` のワイルドカード証明書を先に取る
5. Deploy key の公開鍵を出し、GitHub へ登録する
6. サイトを作る。指定するのはホスト名、Git、WP の有無、例外の PHP

日常の正本は管理画面です。画面が使えないときは、同じ処理を `site-admin` で実行します。

```bash
cp ansible/inventory/stg.example.yml ansible/inventory/stg.yml
ansible-galaxy collection install -r ansible/requirements.yml
ansible-playbook -i ansible/inventory/stg.yml ansible/playbooks/site.yml
```

サイト作成の指定例:

- ホスト名: `hoge-site.test.hoge.com`
- Git: `git@github.com:example/hoge-site.git`
- WP: 作る

本番はホスト名が `hoge-site.com` になるだけで、指定項目は同じです。

操作の正本は [docs/ADMIN.md](docs/ADMIN.md) です。コマンドは補足として、同じ文書に処理内容を書いています。作成時に自動生成するものは [docs/SITE_CREATE.md](docs/SITE_CREATE.md) を見てください。

## まだ手作業のもの

- ConoHa 上の VPS 作成
- プライベートネットワークの接続
- ムームードメインから ConoHa DNS へのネームサーバー変更
- `*.test.hoge.com` の初回レコード
- 本番の `admin.hoge.com` の DNS
- オブジェクトストレージとメールサーバーの契約
- ConoHa API 情報の投入

Terraform での VPS 作成は、中身の再現が通ってから足します。
