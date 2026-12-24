# サイト移管

WP で持つと困るのは、主にサイトを移すときです。データが WP にあることより、サイトの中身が分かれていて渡し漏れることが問題になります。解決方法は、1 サイトを最初から一式で渡せる形にしておくことです。

## CPT を functions.php に書く理由

CPT を `functions.php` に書くのは、移管でも有利です。プラグイン画面の中だけにある設定と違い、ファイルとして一式に含められます。

`functions.php` はテキストなので、移管先でも人が読めます。AI に読ませて、移管先のテーマへ移すこともできます。プラグインの管理画面にだけある CPT は、プラグイン本体、DB の設定、画面操作が揃わないと再現できません。

## 移管一式

1 サイトを移すときは、次をセットにします。

| 中身 | 置き場 |
| --- | --- |
| 公開フロント | Git の `main`。完成品 `public_html` |
| CPT の定義 | `wp-content/themes/company-headless/functions.php` |
| 入稿データ | そのサイトの DB dump |
| 画像 | `uploads` |
| 接続の説明 | フロントが読む REST パス。例: `/wp/wp-json/` |

日次バックアップは DB、uploads、themes をサイト単位で取ります。移管も同じ単位です。

含めないもの:

- この基盤のサーバ設定、Basic 認証、Deploy key
- 他サイトの DB やテーマ
- ログイン用のランダムパス。移管先で作り直す

## この基盤へ受け入れるとき

1. サイトを作る
2. `functions.php` をそのサイトのテーマへ置く
3. DB と uploads を入れる
4. フロントの `public_html` を載せる
5. `/wp/wp-json/` と予約投稿を確認する

URL が同じなら、フロントのルート相対パスはそのまま使えます。

## この基盤から出すとき

相手が WordPress を持てるなら、この一式を渡して入れ直します。相手側で WP を立て、DB と uploads と `functions.php` を入れ、フロントを置きます。タイマー機能と予約投稿は、移管先の WP と cron が続けます。

相手が WordPress を持てないなら、公開に必要な CPT を JSON で書き出し、フロントがその JSON を読む形へ切り替えます。その場合、タイマーの自動更新は移管時点で止まります。公開中の内容は、書き出した時点の状態で固定します。予約していた記事を、移管後に自動では出しません。

## JSON で書き出す方法

書き出しは、サイトがまだこの基盤で公開 REST を返しているうちに行います。サーバへ SSH する必要はありません。ブラウザか、手元の取得で足ります。

### 1. 書き出す CPT を決める

`functions.php` の `register_post_type` を見ます。`show_in_rest` が true のものが対象です。標準の投稿をフロントが使っているなら `posts` も含めます。

`rest_base` があればそれを使います。無ければ CPT 名です。

| CPT | REST |
| --- | --- |
| 投稿 | `/wp/wp-json/wp/v2/posts` |
| `movie` | `/wp/wp-json/wp/v2/movie` |
| `works` で `rest_base` が `works` | `/wp/wp-json/wp/v2/works` |

下書き、予約中、非公開は出しません。公開済みだけです。予約中の記事は、書き出し時点ではまだ公開されていないので JSON に入りません。

### 2. 公開 REST を取る

1 ページ 100 件までです。続きがあるときは `page` を増やします。アイキャッチも取るので `_embed` を付けます。

```text
https://hoge-site.com/wp/wp-json/wp/v2/posts?per_page=100&page=1&orderby=date&order=desc&_embed&status=publish
https://hoge-site.com/wp/wp-json/wp/v2/movie?per_page=100&page=1&orderby=date&order=desc&_embed&status=publish
```

Basic 認証が残っているサイトは、同じユーザーとパスワードで開きます。

応答ヘッダの `X-WP-TotalPages` が 2 以上なら、最終ページまで取ります。取った配列を 1 つの JSON にまとめます。

### 3. 画像を保存する

JSON 内の画像 URL は、いまの `/wp/wp-content/uploads/` を指しています。WP を止めたあとも開けるように、画像ファイルを保存します。

1. JSON から `/wp/wp-content/uploads/` の URL を拾う
2. そのファイルをダウンロードする
3. 移管先で配るパスへ置き、JSON 内の URL を新しいパスへ書き換える

例: `/assets/wp-uploads/2026/12/photo.jpg`

### 4. 置き方

```text
public_html/
  data/
    posts.json
    movie.json
  assets/
    wp-uploads/
```

フロントは `/data/posts.json` のように、ルート相対パスで読みます。`/wp/wp-json/` は見に行きません。

### 5. 手元でまとめて取る場合

サーバ上ではなく、手元で実行する補助です。

Mac でも使えます。追加パッケージは不要です。

```bash
python3 examples/local/export_cpt_json.py \
  --base https://hoge-site.com/wp \
  --types posts,movie \
  --out ./export
```

Basic 認証があるときは `--user` と `--password` を付けます。出力は `export/data/{type}.json` です。画像の保存と URL 書き換えは、この補助の外で行います。

### 6. 切り替え確認

- 公開に必要な CPT が JSON に入っている
- 下書きと予約中が入っていない
- 画像 URL が移管先でも開ける
- フロントが `/wp/wp-json/` ではなく、その JSON を読む
- 予約投稿の予定が、移管時点で止まると分かっている

## やってはいけないこと

- DB だけ渡して `functions.php` を渡さない
- フロントだけ渡して REST の約束を渡さない
- 共有 MariaDB の全体 dump を渡す
- WordPress を持てない相手へ、WP 前提のタイマー更新が続くと説明する
- 予約中の記事を、書き出し済みの公開 JSON に含まれていると思う
