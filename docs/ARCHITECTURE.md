# 構成

図のまとめは [DIAGRAMS.md](DIAGRAMS.md) にあります。

## 方針

- 通常の訪問者が見るのは本番だけ
- stg は社内とクライアント確認用。常時 Basic 認証と検索避け
- 公開するのは `public_html` だけ
- WP と DB はバックエンドのプライベート網に閉じる
- 人が使う操作入口はフロントの `site-admin`。のちに同じ処理を管理画面から呼ぶ
- クライアントも本番サイトは見る。渡す操作権限は WP 入稿だけで、権限は編集者

## URL

| 環境 | 公開 | WP / API |
| --- | --- | --- |
| 本番 | `https://hoge-site.com/` | `https://hoge-site.com/wp/` |
| stg | `https://hoge-site.test.hoge.com/` | `https://hoge-site.test.hoge.com/wp/` |

stg は `*.test.hoge.com` を一度 stg フロントへ向ける。サイト追加時に DNS は触らない。ドメイン直下なので `/assets` がそのまま使える。

## 通信

```text
訪問者
  → フロント Apache
      ├ /            → public_html
      └ /wp/         → バックエンドの対象 WP

クライアント
  → 本番サイトを閲覧
  → /wp/{ランダム}/  → 同じ中継で WP 入稿

社内
  → site-admin / のちの管理画面
```

## サーバ

| 場所 | 置くもの | 置かないもの |
| --- | --- | --- |
| フロント | Apache、静的ファイル、`/wp/` 中継、site-admin | Node.js、WP、DB |
| バックエンド | サイトごとの WP、共有 MariaDB、wp-agent | 公開用の静的サイト |
| メールサーバー | WP 送信用 SMTP | サイトごとの受信箱 |
| オブジェクトストレージ | DB + uploads の日次バックアップ | 公開サイト本体 |

## 決めた運用値

- タイムゾーン: Asia/Tokyo
- 予約投稿: サーバ cron で `wp-cron.php` を実行
- 本番 Git: `main` の pull のみ。push 不可
- ビルド: 各担当。完成品 `public_html` を `main` に置く
- バックアップ: 毎日、サイト単位、オブジェクトストレージ、7 日
- SSH: 公開鍵を登録した人だけ
- DNS: 登録はムームードメイン、運用は ConoHa DNS
