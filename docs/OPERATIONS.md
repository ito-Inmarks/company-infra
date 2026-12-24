# 運用

## サイト作成

```bash
site-admin create \
  --host hoge-site.test.hoge.com \
  --repo git@github.com:example/hoge-site.git \
  --with-wp
```

作成直後は Basic 認証あり。完了条件は、静的表示、`/assets`、`/wp/wp-json/`、uploads、ランダムログイン URL です。

## 更新

| 変更 | 操作 |
| --- | --- |
| ニュース、予約投稿、WP 画像 | クライアントが WP で更新。pull 不要 |
| HTML / CSS / JS | 担当が `public_html` を `main` に入れる。`site-admin pull --host ...` |
| 緊急 | SFTP。事後に Git へ戻す |

`site-admin pull` は `git pull --ff-only origin main` だけです。作業ツリーが汚れていれば失敗します。

## 公開

本番の Basic 認証を外す操作は、公開判断のあとです。stg は外しません。

## まだ自動化していないもの

- VPS 作成
- プライベートネットワーク
- ムームードメインのネームサーバー変更
- 既存ドメインの MX 移設
