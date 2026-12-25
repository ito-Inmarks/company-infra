#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bin"))


def main() -> None:
    work = Path(tempfile.mkdtemp(prefix="company-infra-"))
    repo = work / "sample-repo"
    public_html = repo / "public_html"
    public_html.mkdir(parents=True)
    (public_html / "index.html").write_text("ok\n", encoding="utf-8")
    (public_html / "assets").mkdir()
    (public_html / "assets" / "app.js").write_text("console.log('ok')\n", encoding="utf-8")
    theme_dir = repo / "_wp" / "wp-content" / "themes" / "hoge-site"
    theme_dir.mkdir(parents=True)
    (theme_dir / "style.css").write_text("/*\nTheme Name: Hoge Site\n*/\n", encoding="utf-8")
    (theme_dir / "functions.php").write_text("<?php\n", encoding="utf-8")
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.email=infra@example.com", "-c", "user.name=infra", "commit", "-m", "init"],
        cwd=repo,
        check=True,
        capture_output=True,
    )

    sites_root = work / "sites"
    admin_root = work / "site-admin"
    templates_root = ROOT / "templates"
    config = admin_root / "config.yml"
    admin_root.mkdir()
    config.write_text(
        "\n".join(
            [
                "sites_root: " + sites_root.as_posix(),
                "templates_root: " + templates_root.as_posix(),
                "backend_agent_url: http://127.0.0.1:9080",
                "backend_agent_token_file: " + (admin_root / "token").as_posix(),
                "acme_root: " + (work / "acme").as_posix(),
                "apache_sites_available: " + (work / "apache").as_posix(),
                "apache_sites_enabled: " + (work / "apache-enabled").as_posix(),
                "env_name: stg",
                "staging_parent_host: test.hoge.com",
                "htpasswd_root: " + (work / "company-auth").as_posix(),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    env = os.environ.copy()
    env["SITE_ADMIN_CONFIG"] = str(config)
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "bin" / "site-admin"),
            "create",
            "--host",
            "hoge-site.test.hoge.com",
            "--repo",
            str(repo),
            "--with-wp",
            "--dry-run",
        ],
        env=env,
        text=True,
        capture_output=True,
    )
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        raise SystemExit(result.returncode)
    if "active_theme=hoge-site" not in result.stdout:
        raise SystemExit("作成時に _wp のテーマが選ばれていません")
    cloned_theme = sites_root / "hoge-site.test.hoge.com" / "repo" / "_wp" / "wp-content" / "themes" / "hoge-site" / "style.css"
    if not cloned_theme.is_file():
        raise SystemExit("clone に _wp のテーマがありません")

    conf = sites_root / "hoge-site.test.hoge.com" / "hoge-site.test.hoge.com.conf"
    text = conf.read_text(encoding="utf-8")
    required = [
        "ProxyPass / http://127.0.0.1:",
        "CacheEnable disk",
        "acme-challenge",
        "X-Robots-Tag",
    ]
    missing = [item for item in required if item not in text]
    if missing:
        raise SystemExit("VirtualHost に不足があります: " + ", ".join(missing))
    if "DocumentRoot" in text or "public_html" in text:
        raise SystemExit("入口の VirtualHost が public_html を直接読んでいます")
    htaccess = sites_root / "hoge-site.test.hoge.com" / "repo" / "public_html" / ".htaccess"
    htaccess_text = htaccess.read_text(encoding="utf-8") if htaccess.exists() else ""
    if "AuthType Basic" not in htaccess_text or "RewriteRule ^wp/" not in htaccess_text:
        raise SystemExit("緊急退避用の Basic 認証が .htaccess にありません")
    compose = sites_root / "hoge-site.test.hoge.com" / "compose.yml"
    compose_text = compose.read_text(encoding="utf-8") if compose.exists() else ""
    if "public_html" not in compose_text.replace("\\", "/") or "httpd:2.4@sha256:" not in compose_text:
        raise SystemExit("静的サイトのコンテナ定義がありません")
    apache_conf = sites_root / "hoge-site.test.hoge.com" / "apache.conf"
    apache_text = apache_conf.read_text(encoding="utf-8") if apache_conf.exists() else ""
    if "AllowOverride All" not in apache_text:
        raise SystemExit("コンテナ側が .htaccess を読んでいません")
    print(f"dry-run ok: {work}")


if __name__ == "__main__":
    main()
