# サイト作成で自動生成するもの

1. `/srv/sites/{host}/repo` へ `main` を clone
2. `public_html` の存在確認
3. Basic 認証の htpasswd
4. Apache VirtualHost
   - DocumentRoot = `public_html`
   - `/wp/` をバックエンドへ中継
   - ACME challenge は認証除外
5. `--with-wp` のとき
   - バックエンドへ作成指示
   - サイト専用 DB とユーザ
   - WP コンテナ
   - ランダムログインパス
   - Asia/Tokyo
   - 編集者アカウントは後から発行

失敗したら成功扱いにしません。証明書取得に失敗した場合も同じです。

証明書と PHP / WP の更新手順は [OPERATIONS.md](OPERATIONS.md) の「基盤更新」にまとめています。
