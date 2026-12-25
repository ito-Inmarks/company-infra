# CPT とタイマー機能

通常の公開フロントに PHP はありません。タイマー機能が必要なものは WordPress の CPT を使います。公開フロントは `/wp/wp-json/` から取得します。

## 置き場所

CPT はテーマの `functions.php` で管理します。正本は案件リポジトリです。

```text
_wp/wp-content/themes/{theme}/functions.php
```

`_wp` は `public_html` の外なので公開しません。テーマが複数あるときは `_wp/active-theme` に有効化する名前を書きます。`_wp` が無いサイトだけ、作成時に共通雛形 `company-headless` を使います。

雛形は `templates/wp/theme/company-headless/functions.php` です。CPT は `show_in_rest` を付けます。

## 反映

フロントの pull とは分けます。`functions.php` は入稿の前に載せます。

1. `_wp` を `main` へ入れる
2. 管理画面でテーマを反映する
3. WP で登録する
4. 公開ファイルが揃ったら pull する

テーマ反映は、フロントが `origin/main` の `_wp` を読み、バックエンドへ載せます。配信中の `public_html` は変えません。作成時は、そのときの `_wp` を載せます。

## 誰が触るか

| 作業 | 担当 |
| --- | --- |
| CPT の追加 | 社内担当。`_wp` を Git へ入れ、テーマ反映する |
| CPT の入稿 | クライアント。WP の編集者画面 |
| 表示 | 公開フロントが REST を読む |

WP 画面からのテーマ編集とプラグイン追加は使いません。管理画面が使えないときは次で行います。

```bash
site-admin theme --host hoge-site.test.hoge.com
site-admin plugin --host hoge-site.test.hoge.com --file plugin.zip
```

詳細は [ADMIN.md](ADMIN.md)、移管は [TRANSFER.md](TRANSFER.md) を見てください。
