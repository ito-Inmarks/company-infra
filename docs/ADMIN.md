# 管理画面の操作

社内担当が行う操作の正本は、管理画面です。コマンドは、同じ処理がサーバで何をしているかを確認するための補足です。画面ができるまでの暫定実行にも、同じコマンドを使います。

クライアントは管理画面を使いません。クライアントが触るのは WP 入稿だけです。

## 画面で行う操作

| 操作 | 画面で指定するもの | 処理の中身 |
| --- | --- | --- |
| サイト作成 | ホスト名、Git、WP の有無 | clone、`public_html` 公開、Basic 認証、必要なら WP と `/wp/` 中継 |
| 公開ファイルの反映 | 対象ホスト | そのサイトの `main` を fast-forward で pull |
| 本番の公開 | 対象ホスト | Basic 認証を外す |
| WP イメージの載せ替え | 環境（stg / 本番） | 共通イメージを各サイトのコンテナへ適用。`wp-content` と DB は残す |
| バックアップ | 環境 | サイト単位で DB と uploads を固める |

サイト作成と pull の裏側は、すでに `site-admin` にあります。公開、イメージ載せ替え、バックアップの画面操作は、定型処理が揃ってから載せます。

Ansible、VPS 作成、DNS、証明書の初回取得は、日常の画面操作ではなく基盤のセットアップです。

## サイト作成

画面の指定例:

- ホスト名: `hoge-site.test.hoge.com`
- Git: `git@github.com:example/hoge-site.git`
- WP: 作る

処理の順番:

1. `/srv/sites/{host}/repo` へ `main` を clone する
2. `public_html` があるか確認する。無ければ失敗する
3. Basic 認証のユーザーとパスワードを作り、`secrets/htpasswd` へ置く
4. WP を作る場合
   - ランダムなログインパスを作る
   - バックエンドへ作成を依頼する
   - サイト専用 DB とユーザ、WP コンテナが立つ
5. Apache の VirtualHost を書く。DocumentRoot は `public_html` だけ。WP ありなら `/wp/` を中継する
6. Apache を再読み込みする

失敗したら成功扱いにしません。詳細は [SITE_CREATE.md](SITE_CREATE.md) を見てください。

### 補足: 同じ処理のコマンド

```bash
site-admin create \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git \
  --with-wp
```

| 指定 | 意味 |
| --- | --- |
| `--host` | 公開ホスト名。stg は `{site}.test.hoge.com`、本番は案件ドメイン |
| `--repo` | `main` に `public_html` 完成品がある Git |
| `--with-wp` | 付けるとバックエンドにそのサイトの WP を作る。付けないと静的サイトだけ |

このコマンドが行うこと:

1. ホスト名を検証する
2. Git を clone する
3. Basic 認証を作る
4. `--with-wp` ならログインパスを発行し、バックエンドの `wp-agent` へ作成を依頼する
5. VirtualHost を生成して有効化する
6. 作成結果として Basic 認証情報と、WP ありならログイン URL を出す

任意指定:

| 指定 | 意味 |
| --- | --- |
| `--deploy-key` | clone に使う読み取り専用鍵のパス |
| `--basic-user` / `--basic-pass` | Basic 認証を自分で決める。省略時は自動生成 |
| `--dry-run` | 実サーバを変えず、生成物だけ確認する |

## 公開ファイルの反映

HTML / CSS / JS を更新したときだけ行います。ニュースや予約投稿は WP 側の更新なので、この操作は不要です。

画面では対象ホストを指定します。処理の中身:

1. そのサイトの作業ツリーに未コミット変更が無いか見る。緊急 SFTP の残骸があれば失敗する
2. ブランチが `main` であることを確認する
3. `origin` の `main` を fast-forward で取り込む

### 補足: 同じ処理のコマンド

```bash
site-admin pull --host hoge-site.test.hoge.com
```

| 指定 | 意味 |
| --- | --- |
| `--host` | pull するサイトのホスト名 |

このコマンドが行うこと:

1. サイトディレクトリがあるか確認する
2. `git status --porcelain` が空でなければ止める
3. `HEAD` が `main` でなければ止める
4. `git fetch origin main` のあと `git pull --ff-only origin main` する

## 本番の公開

公開判断のあと、対象の本番ホストの Basic 認証を外します。stg は外しません。

この操作のコマンドはまだありません。画面に載せるときの処理は、対象 VirtualHost から Basic 認証を外して Apache を再読み込みすることです。

## WP イメージの載せ替え

共通の `wp_image` を上げ、先に stg、問題なければ本番の各サイトコンテナへ適用します。プラグイン、CPT、uploads、DB はサイトごとに残ります。手順は [OPERATIONS.md](OPERATIONS.md) を見てください。

一括載せ替えのコマンドはまだありません。

## バックアップ

毎日、サイト単位で DB と uploads を固め、オブジェクトストレージへ 7 日置きます。基盤更新の前にも同じ単位で取ります。

### 補足: 同じ処理のコマンド

```bash
backup-sites --out /var/backups/sites
```

このコマンドが行うこと:

1. バックエンド設定から環境名と MariaDB の接続情報を読む
2. `/srv/wp/` 配下のサイトごとに DB を dump する
3. 同じサイトの `uploads` を tar にする
4. `{out}/{環境名}/{日付}/{ホスト}/` へ置く

オブジェクトストレージへの送信は、このコマンドの外側です。

## 管理画面に載せないもの

| 処理 | 理由 |
| --- | --- |
| `wp-agent` | フロントからバックエンドへの内部受け口。画面は持たない |
| `certbot-renew` | 毎日の自動更新。失敗時だけ Chatwork へ通知する |
| `notify-chatwork` | 通知の動作確認用 |
| Ansible | サーバの中身を揃えるセットアップ |
