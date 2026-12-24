# サイト作成

社内担当の操作は管理画面で行います。GitHub の private リポジトリでは、先にそのホストの Deploy key を登録します。処理の正本は [ADMIN.md](ADMIN.md) です。

## 順番

1. ホスト名と Git を指定し、そのホスト用の Deploy key を作る
2. 表示された公開鍵を、対象リポジトリへ読み取り専用で登録する
3. WP の有無を指定して作成する。ここで初めて clone する

秘密鍵をサーバへ置いただけでは clone できません。

## 自動生成するもの

1. `/srv/sites/{host}/secrets/deploy_key`
2. `/srv/sites/{host}/repo` へ `main` を clone
3. `public_html` の存在確認
4. Basic 認証の htpasswd
5. `public_html/.htaccess` へ認証と、必要なら `/wp/` 中継を追記
6. Apache VirtualHost
   - DocumentRoot = `public_html`
   - `.htaccess` を読む
   - ACME challenge は認証の対象外
7. WP を作る場合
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
site-admin prepare \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git
```

- そのホスト用の鍵を作り、GitHub へ登録する公開鍵を出す
- この段階では clone しない

```bash
site-admin create \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git \
  --with-wp
```

- `--host`: 公開するホスト名
- `--repo`: `main` を clone する Git
- `--with-wp`: バックエンドにそのサイトの WP を作る

登録済みの Deploy key で clone し、Basic 認証、必要なら WP 作成、VirtualHost 生成、Apache 再読み込みまでを順に行います。鍵が未登録のまま create すると、公開鍵を出して止めます。各指定の意味は [ADMIN.md](ADMIN.md) にあります。
