# company-infra

社内サイト共通のサーバ基盤です。案件リポジトリとは分けて管理します。

対象は ConoHa VPS 3.0 です。本番 2 台、stg 2 台。1 サイト 1 サーバにはしません。

## 何をするか

- フロント: 静的ファイル配信、`/wp/` 中継、社内管理の裏側処理
- バックエンド: サイトごとの WP コンテナ、共有 MariaDB
- サイト作成と `git pull` を定型処理にする

WP は脆弱性が多く、PHP 保守も続くため、本来は microCMS のような外部サービスへ寄せる方がよいと考えています。切り替えられない案件に限り、WP をバックエンドへ隔離しています。詳細は [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) を見てください。

管理画面は、この定型処理が安定してから載せます。最初は `site-admin` コマンドで動かします。

## ディレクトリ

```text
ansible/          サーバの中身を揃える
templates/        Apache / WP / cron の型
bin/site-admin    サイト作成・pull・WP 作成
docs/             構成、階層、運用
examples/local/   手元確認用
```

詳細は次を見てください。

- 図のまとめ: [docs/DIAGRAMS.md](docs/DIAGRAMS.md)
- 構成: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- 階層と理由: [docs/DIRECTORY.md](docs/DIRECTORY.md)
- 運用、PHP / WP / 証明書の更新: [docs/OPERATIONS.md](docs/OPERATIONS.md)
- Chatwork 通知: [docs/NOTIFY.md](docs/NOTIFY.md)

## 最初の使い方

1. `ansible/inventory/stg.example.yml` をコピーして実 IP を書く
2. stg のフロントとバックエンドへ Ansible を流す
3. フロントで `site-admin create` を実行する

```bash
cp ansible/inventory/stg.example.yml ansible/inventory/stg.yml
ansible-galaxy collection install -r ansible/requirements.yml
ansible-playbook -i ansible/inventory/stg.yml ansible/playbooks/site.yml

# フロントサーバ上
site-admin create \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git \
  --with-wp
```

本番はホスト名が `hoge-site.com` になるだけで、同じコマンドです。

## まだ手作業のもの

- ConoHa 上の VPS 作成
- プライベートネットワークの接続
- ムームードメインから ConoHa DNS へのネームサーバー変更
- `*.test.hoge.com` の初回レコード
- オブジェクトストレージとメールサーバーの契約

Terraform での VPS 作成は、中身の再現が通ってから足します。
