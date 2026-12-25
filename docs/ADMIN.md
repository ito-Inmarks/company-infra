# 管理画面の操作

日常の操作は管理画面です。管理画面が使えないときの保険は SFTP です。サーバへ入ってコマンドを打つことは、日常操作にも緊急退避にも入れません。

画面は各環境のフロントに置きます。stg は `https://admin.test.hoge.com/`、本番は `https://admin.hoge.com/` です。入口は Basic 認証です。認証情報は `/opt/site-admin/secrets/admin-basic` にあります。stg の HTTPS は、ワイルドカード証明書を取ったあと Ansible を再適用すると有効になります。

コマンドは、同じ処理がサーバで何をしているかを確認するための補足です。画面が使えないときも、同じ処理を使います。

クライアントは管理画面を使いません。クライアントが触るのは WP 入稿だけです。テーマは案件リポジトリの `_wp` が正本で、社内担当がこの画面から反映します。プラグイン zip もこの画面から上げます。WP 画面からは入れません。入稿用アカウント経由で任意の PHP を置かれにくくするためです。

## 画面で行う操作

| 操作                  | 画面で指定するもの          | 処理の中身                                                                            |
| --------------------- | --------------------------- | ------------------------------------------------------------------------------------- |
| Deploy key の準備     | ホスト名、Git               | そのホスト用の鍵を作り、GitHub へ登録する公開鍵を出す                                 |
| サイト作成            | ホスト名、Git、WP の有無、例外の PHP | Deploy key 登録後に clone、`public_html` をコンテナへマウント、Basic 認証、必要なら WP 初期化と `_wp` のテーマ載せ、証明書と HTTPS |
| 例外の PHP            | 対象ホスト                  | そのサイトの配信コンテナへ PHP を入れる。ホスト全体へは入れない                       |
| 公開ファイルの反映    | 対象ホスト                  | そのサイトの `main` を fast-forward で pull。バックエンドのテーマは変えない           |
| テーマの反映          | 対象ホスト                  | `origin/main` の `_wp` をバックエンドのテーマへ載せる。入稿前に行う。`public_html` は変えない |
| 本番の公開            | 対象ホスト                  | Basic 認証を外す。緊急時は SFTP で認証ファイルをコメントアウトする                    |
| WP イメージの載せ替え | 環境（stg / 本番）          | 共通イメージを各サイトのコンテナへ適用。`wp-content` と DB は残す                     |
| 配信イメージの載せ替え | 環境（stg / 本番）          | `httpd` と PHP の配信コンテナを新しいイメージへ差し替える。`public_html` は残す     |
| バックアップ          | 環境                        | サイト単位で DB、uploads、themes、plugins を固める                                    |
| CPT の設定            | 対象ホスト                  | Git の `_wp` をそのサイトのテーマへ載せる。詳細は [CPT.md](CPT.md)                     |
| プラグイン            | 対象ホスト、zip             | そのサイトの `plugins` へ展開し、有効化する                                           |
| REST キャッシュ       | 自動                        | WP 更新時に捨てる。詳細は [CACHE.md](CACHE.md)                                        |

Deploy key の準備、サイト作成、pull、テーマ反映、公開、例外の PHP、バックアップ、プラグイン上げ、WP と配信イメージの載せ替えの裏側は、すでに定型処理にあります。画面は、これらの処理を呼ぶだけにします。

Ansible、VPS 作成、DNS、stg ワイルドカード証明書の初回取得は、日常の画面操作ではなく基盤のセットアップです。

## Deploy key の準備

GitHub の private リポジトリを clone するには、先にそのホスト用の公開鍵を Deploy key として登録します。秘密鍵は `/srv/sites/{host}/secrets/deploy_key` に置きます。ホストごとに鍵を分けます。stg と本番が同じ Git を使う場合も、鍵は別々に作り、同じリポジトリへ両方登録します。

画面の指定:

- ホスト名: `hoge-site.test.hoge.com`
- Git: `git@github.com:example/hoge-site.git`

処理の順番:

1. そのホスト用の鍵が無ければ作る
2. 公開鍵を画面に出す
3. 担当が GitHub の対象リポジトリへ、読み取り専用の Deploy key として登録する

登録が終わるまで clone しません。

### 補足: 同じ処理のコマンド

```bash
site-admin prepare \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git
```

このコマンドが行うこと:

1. `/srv/sites/{host}/secrets/` を作る
2. `deploy_key` が無ければ ed25519 の鍵を作る
3. 公開鍵を表示する

## サイト作成

Deploy key を使う Git では、準備と GitHub 登録のあとで作成します。

画面の指定例:

- ホスト名: `hoge-site.test.hoge.com`
- Git: `git@github.com:example/hoge-site.git`
- WP: 作る
- PHP: 使わない

処理の順番:

1. 登録済みの Deploy key で `/srv/sites/{host}/repo` へ `main` を clone する
2. `public_html` があるか確認する。無ければ失敗する
3. Basic 認証のユーザーとパスワードを作り、`/etc/apache2/company-auth/{host}.htpasswd` へ置く。認証行は `public_html/.htaccess` の先頭へ足す
4. WP を作る場合
   - ランダムなログインパスを作る
   - バックエンドへ作成を依頼する
   - サイト専用 DB とユーザ、WP コンテナが立つ
   - clone した `_wp` があればそのテーマを載せ、無ければ共通雛形を使う
   - WP 本体を初期化し、指定のテーマを有効化し、編集者を作る
5. そのサイトの配信コンテナを立てる。`public_html` だけをマウントする。PHP を使う指定のときだけ、そのコンテナへ PHP を入れる
6. 入口の Apache VirtualHost を書く。そのサイトのコンテナへ中継する。WP ありなら `/wp/wp-json/` をキャッシュする
7. 証明書を取り、HTTPS の VirtualHost を書き、HTTP は HTTPS へ寄せる。stg は既存のワイルドカードを使う
8. Apache を再読み込みする
9. 完了条件を確認する。失敗したら作成成功にしない

失敗したら成功扱いにしません。詳細は [SITE_CREATE.md](SITE_CREATE.md) を見てください。

### 補足: 同じ処理のコマンド

```bash
site-admin create \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git \
  --with-wp
```

| 指定        | 意味                                                                   |
| ----------- | ---------------------------------------------------------------------- |
| `--host`    | 公開ホスト名。stg は `{site}.test.hoge.com`、本番は案件ドメイン        |
| `--repo`    | `main` に `public_html` 完成品がある Git                               |
| `--with-wp` | 付けるとバックエンドにそのサイトの WP を作る。付けないと静的サイトだけ |
| `--with-php` | 付けると、そのサイトの配信コンテナへ PHP を入れる。付けないと静的配信だけ |

このコマンドが行うこと:

1. ホスト名を検証する
2. Git が SSH なら、そのホストの `deploy_key` で clone する。鍵が無ければ鍵だけ作って止め、公開鍵の登録を待つ
3. Basic 認証を作る
4. `--with-wp` ならログインパスを発行し、バックエンドの `wp-agent` へ作成を依頼する
5. 配信コンテナを立て、VirtualHost を生成して有効化する
6. 証明書を取り、HTTPS へ寄せる
7. 静的表示、ルート相対パス、証明書、HTTPS への寄せを確認する。WP ありなら REST、uploads、ログイン URL も確認する
8. 作成結果として Basic 認証情報と、WP ありならログイン URL と編集者を出す

任意指定:

| 指定                            | 意味                                                                      |
| ------------------------------- | ------------------------------------------------------------------------- |
| `--deploy-key`                  | clone に使う秘密鍵のパス。省略時は `/srv/sites/{host}/secrets/deploy_key` |
| `--basic-user` / `--basic-pass` | Basic 認証を自分で決める。省略時は自動生成                                |
| `--dry-run`                     | 実サーバを変えず、生成物だけ確認する                                      |

## 公開ファイルの反映

HTML / CSS / JS を更新したときだけ行います。ニュースや予約投稿は WP 側の更新なので、この操作は不要です。

画面では対象ホストを指定します。処理の中身:

1. そのサイトの作業ツリーに未コミット変更が無いか見る。緊急 SFTP の残骸があれば失敗する
2. ブランチが `main` であることを確認する
3. そのホストの Deploy key で `origin` の `main` を fast-forward で取り込む

### 補足: 同じ処理のコマンド

```bash
site-admin pull --host hoge-site.test.hoge.com
```

| 指定     | 意味                      |
| -------- | ------------------------- |
| `--host` | pull するサイトのホスト名 |

このコマンドが行うこと:

1. サイトディレクトリがあるか確認する
2. `git status --porcelain` が空でなければ止める
3. `HEAD` が `main` でなければ止める
4. そのホストの `secrets/deploy_key` を使って `git fetch origin main` し、`git pull --ff-only origin main` する

この pull はフロントの公開ファイルだけを更新します。バックエンドのテーマは変えません。

## テーマの反映

入稿の前に、`main` の `_wp` をバックエンドへ載せます。公開ファイルの pull とは別です。

```bash
site-admin theme --host hoge-site.test.hoge.com
```

裏側では `git fetch origin main` し、`origin/main` の `_wp` を読んで載せます。`public_html` は変えません。

## 本番の公開

公開判断のあと、対象の本番ホストの Basic 認証を外します。stg は外しません。

画面が使えないときは次でも外せます。

```bash
site-admin publish --host hoge-site.com
```

処理の中身は、`secrets/basic_auth` を off にし、`public_html/.htaccess` の認証行を外すことです。

管理画面が使えないときの緊急退避。SSH もコマンドも使いません。

1. SFTP で `public_html/.htaccess` を取る
2. `# BEGIN company-infra` 内の `AuthType Basic` から `Require valid-user` までをコメントアウトする
3. 同じ場所へ上げる

そのサイトのコンテナ内 Apache は `.htaccess` をその都度読むので、上げた直後に効きます。パスワードファイルは `/etc/apache2/company-auth/{host}.htpasswd` のままです。`/wp/` の中継も同じ `.htaccess` に書いてあるので、認証を外せば入稿側も見られます。案件の `.htaccess` で、そのサイトの WP 以外へ中継することはできません。

SFTP の入口は `site-sftp` です。公開鍵は `ansible/inventory/group_vars/all.yml` の `sftp_keys` に書き、Ansible が `/etc/ssh/sftp-authorized_keys/site-sftp` へ置きます。空のあいだは入れません。入れる範囲は `/srv/sites` だけです。

## 例外の PHP

通常サイトの配信コンテナに PHP はありません。作成後に PHP が必要になったサイトだけ、そのコンテナを PHP 入りへ載せ替えます。ホストへ PHP は入れません。

画面が使えないときは次でも入れます。

```bash
site-admin php --host hoge-site.test.hoge.com
```

このコマンドが行うこと:

1. そのサイトの `with_php` を on にする
2. 配信コンテナの定義を PHP 入りへ書き換える
3. そのサイトのコンテナだけ作り直す
4. そのコンテナから出られる先を、改めてそのサイトの WP だけにする

## WP イメージの載せ替え

共通の `wp_image` を上げ、先に stg、問題なければ本番の各サイトコンテナへ適用します。プラグイン、CPT、uploads、DB はサイトごとに残ります。手順は [OPERATIONS.md](OPERATIONS.md) を見てください。

画面が使えないときは次でも載せ替えます。先に Ansible で `wp_image` を新しい値にしてから実行します。

```bash
site-admin image-replace
```

`wp-content` と DB は残し、コンテナだけ差し替えます。

## 配信イメージの載せ替え

共通の `front_static_image` と `front_php_image` を上げ、先に stg、問題なければ本番の各サイト配信コンテナへ適用します。`public_html` はそのまま残します。手順は [OPERATIONS.md](OPERATIONS.md) を見てください。

画面が使えないときは次でも載せ替えます。先に Ansible で配信イメージを新しい値にしてから実行します。

```bash
site-admin front-image-replace
```

このコマンドが行うこと:

1. 静的配信用と PHP 用のイメージを pull する
2. 各サイトの compose を、いまのイメージ名で書き直す
3. そのサイトの配信コンテナだけ作り直す
4. 出口制限を付け直す

`--host` を付けると、そのサイトだけ載せ替えます。

## バックアップ

毎日、サイト単位で DB、uploads、themes、plugins を固め、オブジェクトストレージへ 7 日置きます。基盤更新の前にも同じ単位で取ります。

### 補足: 同じ処理のコマンド

```bash
backup-sites --out /var/backups/sites
```

このコマンドが行うこと:

1. バックエンド設定から環境名と MariaDB の接続情報を読む
2. `/srv/wp/` 配下のサイトごとに DB を dump する
3. 同じサイトの `uploads`、`themes`、`plugins` を tar にする
4. `{out}/{環境名}/{日付}/{ホスト}/` へ置く
5. 7 日より古い世代を消す
6. `backup_remote` があればオブジェクトストレージへ送る

戻すときは、バックエンドで対象ホストとバックアップディレクトリを指定します。

```bash
backup-restore --host hoge-site.com --from /var/backups/sites/prod/2026-12-25/hoge-site.com
```

## 管理画面に載せないもの

| 処理              | 理由                                                   |
| ----------------- | ------------------------------------------------------ |
| `wp-agent`        | フロントからバックエンドへの内部受け口。画面は持たない |
| `certbot-renew`   | 毎日の自動更新。更新後に Apache を再読み込みし、失敗時だけ Chatwork へ通知する |
| `site-watch`      | 5 分おきに公開 URL とディスクを見る。失敗時だけ Chatwork へ通知する |
| `certbot-issue-stg` | stg のワイルドカード初回取得。ConoHa DNS へ TXT を置く |
| `notify-chatwork` | 通知の動作確認用                                       |
| Ansible           | サーバの中身を揃えるセットアップ                       |
