# 手元確認

サーバがなくても、テンプレート生成とサイト作成処理の下書きを確認できます。これは開発用です。日常の操作は管理画面です。

```bash
python -m pip install jinja2 pyyaml
python examples/local/dry_create.py
```

成功すると、一時ディレクトリに clone 結果と VirtualHost の下書きが出ます。
