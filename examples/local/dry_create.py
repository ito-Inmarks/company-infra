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

    conf = sites_root / "hoge-site.test.hoge.com" / "hoge-site.test.hoge.com.conf"
    text = conf.read_text(encoding="utf-8")
    required = [
        "DocumentRoot",
        "public_html",
        "AllowOverride All",
        "ProxyPassReverse /wp/",
        "CacheEnable disk",
        "acme-challenge",
        "X-Robots-Tag",
    ]
    missing = [item for item in required if item not in text]
    if missing:
        raise SystemExit("VirtualHost に不足があります: " + ", ".join(missing))
    htaccess = sites_root / "hoge-site.test.hoge.com" / "repo" / "public_html" / ".htaccess"
    htaccess_text = htaccess.read_text(encoding="utf-8") if htaccess.exists() else ""
    if "AuthType Basic" not in htaccess_text or "RewriteRule ^wp/" not in htaccess_text:
        raise SystemExit("緊急退避用の Basic 認証が .htaccess にありません")
    if "repo/public_html" not in text.replace("\\", "/"):
        raise SystemExit("DocumentRoot が public_html ではありません")
    print(f"dry-run ok: {work}")


if __name__ == "__main__":
    main()
