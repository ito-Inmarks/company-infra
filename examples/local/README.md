# 手元確認

サーバがなくても、テンプレート生成とサイト作成処理の下書きを確認できます。これは開発用です。日常の操作は管理画面です。

```bash
python -m pip install jinja2 pyyaml
python examples/local/dry_create.py
```

成功すると、一時ディレクトリに clone 結果と VirtualHost の下書きが出ます。

移管で WordPress を持てない相手へ渡すときは、oisinbo の SSG を参考に静的化します。oisinbo 案件は `pnpm build:ssg` を使います。他のサイトは次の補助で `data/static.json` と `data/media/` を作れます。

Mac でも使えます。追加パッケージは不要です。

```bash
python3 examples/local/export_cpt_json.py \
  --base https://hoge-site.com/wp \
  --types posts,movie \
  --out ./export
```

手順は [docs/TRANSFER.md](../../docs/TRANSFER.md) を見てください。
