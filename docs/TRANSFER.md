# サイト移管

WP で持つと困るのは、主にサイトを移すときです。データが WP にあることより、サイトの中身が分かれていて渡し漏れることが問題になります。解決方法は、1 サイトを最初から一式で渡せる形にしておくことです。

通常運用は、訪問時に `/wp/wp-json/` を取ります。予約投稿を自動で出すためです。SSG は日常の公開方法には使いません。WordPress を止めて渡すときの静的化だけ、oisinbo の SSG を参考にします。

参考にする仕様は `D:\works\oisinbo\docs\SSG.md` です。oisinbo 自身の移管は、その案件の `pnpm build:ssg` を使います。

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

相手が WordPress を持てないなら、oisinbo の SSG と同じ考え方で静的化します。公開中の CPT を取り、画像をローカルへ落とし、フロントが静的データを読む形へ切り替えます。その場合、タイマーの自動更新は移管時点で止まります。公開中の内容は、書き出した時点の状態で固定します。予約していた記事を、移管後に自動では出しません。

静的化は、サイトがまだこの基盤で公開 REST を返しているうちに行います。ビルドは担当者の手元で行い、この基盤のフロントへ Node.js は置きません。

## WP を持てない相手へ渡す静的化

oisinbo の SSG で参考にする点は次のとおりです。

| 項目 | 移管時の扱い |
| --- | --- |
| データ | 公開 REST を全ページ取り、`data/static.json` にする |
| 画像 | `wp-content/uploads` を `data/media/` へ落とし、JSON 内の URL を `/data/media/...` へ書き換える |
| ランタイム | WordPress API を呼ばない |
| HTML | そのサイトの作りに合わせる。oisinbo のような SPA は、必要なら主要ルートを静的 HTML 化する |
| 対象 | 公開済みだけ。下書き、予約中、非公開、`/preview/` は出さない |

### oisinbo

案件の SSG 手順を使います。

```bash
pnpm fetch-static-data
pnpm build:ssg
```

成果物は `data/static.json`、`data/media/`、主要ルートの HTML です。詳細は `D:\works\oisinbo\docs\SSG.md` を見てください。

### 他のサイト

oisinbo と同じ成果物の形に揃えます。`static.json` の中身は、そのサイトの CPT に合わせます。ニュースとムービー専用のスキーマへ無理に合わせる必要はありません。

1. `functions.php` の `register_post_type` を見る。`show_in_rest` が true のものが対象。標準の投稿をフロントが使っているなら `posts` も含める
2. `rest_base` があればそれを使う。無ければ CPT 名
3. 公開 REST を全ページ取る。1 ページ 100 件。`_embed` を付ける
4. 取った内容を `data/static.json` にまとめる
5. JSON 内の `/wp/wp-content/uploads/` を `data/media/` へ保存し、URL を `/data/media/...` へ書き換える
6. フロントが `/data/static.json` を読み、`/wp/wp-json/` を見ないように切り替える

取得例:

```text
https://hoge-site.com/wp/wp-json/wp/v2/posts?per_page=100&page=1&orderby=date&order=desc&_embed&status=publish
https://hoge-site.com/wp/wp-json/wp/v2/movie?per_page=100&page=1&orderby=date&order=desc&_embed&status=publish
```

Basic 認証が残っているサイトは、同じユーザーとパスワードで開きます。応答ヘッダの `X-WP-TotalPages` を見て、最終ページまで取ります。

画像の置き方は oisinbo と同じです。

| 項目 | 値 |
| --- | --- |
| ディスク | `data/media/{uploads 以降の相対パス}` |
| JSON 上のパス | `/data/media/{相対パス}` |
| 例 | `/wp/wp-content/uploads/2026/12/photo.jpg` → `/data/media/2026/12/photo.jpg` |

失敗した画像は警告を出し、元 URL のまま残して作業は続けます。

置き方:

```text
public_html/
  data/
    static.json
    media/
```

フロントはルート相対パスの `/data/static.json` を読みます。

### 手元でまとめて取る場合

サーバ上ではなく、手元で実行する補助です。oisinbo 以外のサイト向けです。oisinbo は案件の SSG を使います。

Mac でも使えます。追加パッケージは不要です。

```bash
python3 examples/local/export_cpt_json.py \
  --base https://hoge-site.com/wp \
  --types posts,movie \
  --out ./export
```

Basic 認証があるときは `--user` と `--password` を付けます。出力は `export/data/static.json` と `export/data/media/` です。

### 切り替え確認

- 成果物内に `data/static.json` がある
- 公開に必要な CPT が入っている
- 下書きと予約中が入っていない
- 記事画像が `/data/media/` から表示される
- フロントが `/wp/wp-json/` ではなく、`/data/static.json` を読む
- 公開ページから WordPress API への通信がない
- 予約投稿の予定が、移管時点で止まると分かっている

## やってはいけないこと

- DB だけ渡して `functions.php` を渡さない
- フロントだけ渡して REST の約束を渡さない
- 共有 MariaDB の全体 dump を渡す
- WordPress を持てない相手へ、WP 前提のタイマー更新が続くと説明する
- 予約中の記事を、書き出し済みの公開データに含まれていると思う
- 日常運用を SSG に戻して、予約投稿の自動公開を止める
