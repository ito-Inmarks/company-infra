#!/usr/bin/env python3
"""公開 REST から CPT を JSON へ書き出す。サーバ上ではなく手元で使う。"""
from __future__ import annotations

import argparse
import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def fetch_json(url: str, user: str | None, password: str | None) -> tuple[object, dict]:
    req = urllib.request.Request(url)
    if user is not None and password is not None:
        token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
        req.add_header("Authorization", f"Basic {token}")
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            headers = {k.lower(): v for k, v in res.headers.items()}
            return json.loads(res.read().decode("utf-8")), headers
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"取得に失敗しました: {exc.code} {url}\n{body}") from exc


def export_type(base: str, post_type: str, user: str | None, password: str | None) -> list:
    items: list = []
    page = 1
    total_pages = 1
    while page <= total_pages:
        query = urllib.parse.urlencode(
            {
                "per_page": 100,
                "page": page,
                "orderby": "date",
                "order": "desc",
                "_embed": "1",
                "status": "publish",
            }
        )
        url = f"{base.rstrip('/')}/wp-json/wp/v2/{post_type}?{query}"
        payload, headers = fetch_json(url, user, password)
        if not isinstance(payload, list):
            raise SystemExit(f"一覧ではありません: {url}")
        items.extend(payload)
        total_pages = int(headers.get("x-wp-totalpages", "1"))
        page += 1
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description="公開 CPT を JSON へ書き出す")
    parser.add_argument("--base", required=True, help="例: https://hoge-site.com/wp")
    parser.add_argument("--types", required=True, help="例: posts,movie")
    parser.add_argument("--out", required=True)
    parser.add_argument("--user")
    parser.add_argument("--password")
    args = parser.parse_args()

    out_dir = Path(args.out) / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    exported = []
    for post_type in [item.strip() for item in args.types.split(",") if item.strip()]:
        items = export_type(args.base, post_type, args.user, args.password)
        dest = out_dir / f"{post_type}.json"
        dest.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        exported.append({"type": post_type, "count": len(items), "file": str(dest)})
        print(f"{post_type}: {len(items)}")

    manifest = {
        "base": args.base,
        "types": exported,
    }
    (Path(args.out) / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
