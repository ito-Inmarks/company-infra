# サイト作成

社内担当の操作は管理画面で行います。GitHub の private リポジトリでは、先にそのホストの Deploy key を登録します。処理の正本は [ADMIN.md](ADMIN.md) です。

## 順番

1. ホスト名と Git を指定し、そのホスト用の Deploy key を作る
2. 表示された公開鍵を、対象リポジトリへ読み取り専用で登録する
3. WP の有無と、例外の PHP の有無を指定して作成する。ここで初めて clone する

秘密鍵をサーバへ置いただけでは clone できません。

## 自動生成するもの

1. `/srv/sites/{host}/secrets/deploy_key`
2. `/srv/sites/{host}/repo` へ `main` を clone
3. `public_html` の存在確認。`_wp` があればテーマとして読む
4. Basic 認証の htpasswd を `/etc/apache2/company-auth/{host}.htpasswd` へ置く
5. WP を作る場合
   - バックエンドへ作成指示
   - サイト専用 DB とユーザ
   - WP コンテナ
   - ランダムログインパス
   - Asia/Tokyo
   - WP 本体の初期化
   - `_wp` のテーマを載せる。無ければ共通雛形 `company-headless`
   - 指定のテーマの有効化
   - 編集者アカウント
6. `public_html/.htaccess` へ認証と、必要なら `/wp/` 中継を追記。案件側の `.htaccess` に他への中継があれば失敗する
7. そのサイトの配信コンテナ
   - `public_html` だけを読み取り専用でマウントする
   - 通常は静的配信。例外指定のときだけ PHP を入れる
   - `.htaccess` を読む
   - コンテナから出られる先は、そのサイトの WP だけにする
8. 入口の Apache VirtualHost
   - そのサイトのコンテナへ中継する
   - ACME challenge は認証の対象外
   - WP ありなら `/wp/wp-json/` をキャッシュする
9. 証明書を取る。stg は既存のワイルドカードを使う
10. HTTPS の VirtualHost を書き、HTTP は HTTPS へ寄せる
11. 完了条件を確認する。静的表示、ルート相対パス、証明書、HTTP から HTTPS への寄せ。WP ありなら `/wp/wp-json/`、uploads、ランダムログイン URL、`/wp/wp-login.php` の 404

失敗したら成功扱いにしません。証明書取得や完了条件の確認に失敗した場合も同じです。途中まで作ったものは戻します。確認はサーバ上から Host 付きで行います。DNS がまだ外を向いていなくても実行します。

証明書と PHP / WP の更新手順は [OPERATIONS.md](OPERATIONS.md) の「基盤更新」にまとめています。

## 補足: コマンドが行うこと

画面が使えないときの実行と、処理内容の確認用です。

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
- `--with-php`: そのサイトの配信コンテナへ PHP を入れる。付けないと静的配信だけ

登録済みの Deploy key で clone し、Basic 認証、配信コンテナ、必要なら WP 作成と初期化、VirtualHost 生成、証明書取得、HTTPS への寄せまでを順に行います。鍵が未登録のまま create すると、公開鍵を出して止めます。各指定の意味は [ADMIN.md](ADMIN.md) にあります。
