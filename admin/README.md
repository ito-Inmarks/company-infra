# 管理画面

社内担当の操作入口です。各環境のフロントに置きます。

- stg: `https://admin.test.hoge.com/`
- 本番: `https://admin.hoge.com/`

画面は静的ファイルです。操作は `/api/` が既存の `site-admin` を呼びます。ホストへ PHP と Node.js は置きません。

入口は Basic 認証です。認証情報は `/opt/site-admin/secrets/admin-basic` にあります。

操作の一覧は [docs/ADMIN.md](../docs/ADMIN.md) を見てください。
