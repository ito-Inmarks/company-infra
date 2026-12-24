# サイト作成

社内担当の操作は管理画面で行います。指定するのはホスト名、Git リポジトリ、WP を作るかどうかだけです。処理の正本は [ADMIN.md](ADMIN.md) です。

## 自動生成するもの

1. `/srv/sites/{host}/repo` へ `main` を clone
2. `public_html` の存在確認
3. Basic 認証の htpasswd
4. Apache VirtualHost
   - DocumentRoot = `public_html`
   - `/wp/` をバックエンドへ中継
   - ACME challenge は認証除外
5. WP を作る場合
   - バックエンドへ作成指示
   - サイト専用 DB とユーザ
   - WP コンテナ
   - ランダムログインパス
   - Asia/Tokyo
   - 編集者アカウントは後から発行

失敗したら成功扱いにしません。証明書取得に失敗した場合も同じです。

証明書と PHP / WP の更新手順は [OPERATIONS.md](OPERATIONS.md) の「基盤更新」にまとめています。

## 補足: コマンドが行うこと

画面ができるまでの暫定実行と、処理内容の確認用です。

```bash
site-admin create \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git \
  --with-wp
```

- `--host`: 公開するホスト名
- `--repo`: `main` を clone する Git
- `--with-wp`: バックエンドにそのサイトの WP を作る

実行すると、clone、Basic 認証、必要なら WP 作成、VirtualHost 生成、Apache 再読み込みまでを順に行います。各指定の意味は [ADMIN.md](ADMIN.md) の「サイト作成」にあります。
