# CPT とタイマー機能

フロントに PHP はありません。予約公開や、時刻で出し分ける表示など、どうしてもタイマー機能が必要なものは WordPress の CPT を使います。公開フロントは `/wp/wp-json/` から取得します。

## 置き場所

CPT はプラグインではなく、そのサイトのテーマ `functions.php` で管理します。

```text
/srv/wp/{host}/wp-content/themes/company-headless/functions.php
```

理由:

- ファイルを上げるだけで、そのサイトの CPT 設定になる
- テキストなので、人も AI も読んで編集できる
- Git で差分、履歴、レビューができる
- プラグイン画面や独自管理画面に設定が隠れない

サイトごとに CPT が違ってよいです。共通なのは「`functions.php` に書く」ことです。

雛形は `templates/wp/theme/company-headless/functions.php` です。CPT は `show_in_rest` を付け、REST から取れるようにします。

## 誰が触るか

| 作業                           | 担当                                                                        |
| ------------------------------ | --------------------------------------------------------------------------- |
| CPT の追加、項目、予約の仕組み | 社内担当。`functions.php` を編集して上げる                                  |
| CPT の入稿、予約投稿           | クライアント。WP の編集者画面                                               |
| 表示                           | 公開フロントが REST を読む。応答はフロントでキャッシュし、WP 更新時に捨てる |

WP 管理画面のテーマ編集とプラグイン追加は使いません。WP 画面から PHP を置けると、入稿用アカウントが乗っ取られたときにサーバ上へ任意のコードを足されやすいからです。`DISALLOW_FILE_EDIT` と `DISALLOW_FILE_MODS` で、その入口を閉じます。編集した `functions.php` と、必要なプラグイン zip は、社内の共通管理画面から上げます。クライアントに渡すのは入稿だけです。

管理画面ができるまでは、同じ処理を次で行います。日常操作をコマンド前提にはしません。

```bash
site-admin theme --host hoge-site.test.hoge.com --file functions.php
site-admin plugin --host hoge-site.test.hoge.com --file plugin.zip
```

## 移管

CPT を `functions.php` に書くのは、移管でも有利です。プラグイン画面の中だけにある設定と違い、ファイルとして一式に含められます。

相手が WordPress を持てるなら、フロント、`functions.php`、DB、uploads の一式を渡して入れ直します。相手が WordPress を持てないなら、公開データを `data/static.json` と `data/media/` へ静的化し、フロントがその JSON を読む形へ切り替えます。その場合、タイマーの自動更新は移管時点で止まります。

静的化の手順は [TRANSFER.md](TRANSFER.md) の「WP を持てない相手へ渡す静的化」を見てください。

## 予約投稿との関係

WP の予約投稿と、サーバ cron の `wp-cron.php` を使います。cron は 1 分おきです。公開後は、そのホストの REST キャッシュを捨てます。詳細は [CACHE.md](CACHE.md) と [OPERATIONS.md](OPERATIONS.md) を見てください。
