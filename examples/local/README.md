# 手元確認

サーバがなくても、テンプレート生成と `site-admin create --dry-run` を確認できます。

```bash
python -m pip install jinja2 pyyaml
python examples/local/dry_create.py
```

成功すると、一時ディレクトリに clone 結果と VirtualHost の下書きが出ます。
