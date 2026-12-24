#!/usr/bin/env python3
"""公開 REST から移管用の static.json と media を作る。oisinbo 以外のサイト向け。"""
from __future__ import annotations

import argparse
import base64
import json
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

UPLOADS_MARKER = "/wp-content/uploads/"
PUBLIC_MEDIA_PREFIX = "/data/media/"
URL_IN_TEXT_RE = re.compile(
    r"(?:https?:)?//[^\s\"'<>]+/wp-content/uploads/[^\s\"'<>,]+"
    r"|/(?:wp/)?wp-content/uploads/[^\s\"'<>,]+",
    re.IGNORECASE,
)
CONCURRENCY = 6


def fetch(url: str, user: str | None, password: str | None) -> tuple[bytes, dict]:
    req = urllib.request.Request(url)
    if user is not None and password is not None:
        token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
        req.add_header("Authorization", f"Basic {token}")
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            headers = {k.lower(): v for k, v in res.headers.items()}
            return res.read(), headers
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"取得に失敗しました: {exc.code} {url}\n{body}") from exc


def fetch_json(url: str, user: str | None, password: str | None) -> tuple[object, dict]:
    raw, headers = fetch(url, user, password)
    return json.loads(raw.decode("utf-8")), headers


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


def strip_url_noise(raw_url: str) -> str:
    cleaned = str(raw_url or "").strip().replace("&amp;", "&")
    cleaned = re.sub(r"[,.;:]+$", "", cleaned)
    return re.sub(r"[#?].*$", "", cleaned)


def origin_of(base: str) -> str:
    parsed = urllib.parse.urlparse(base)
    return f"{parsed.scheme}://{parsed.netloc}"


def normalize_remote_url(raw_url: str, base: str) -> str:
    cleaned = strip_url_noise(raw_url)
    if not cleaned:
        return ""
    if cleaned.startswith("//"):
        return f"https:{cleaned}"
    if cleaned.startswith("/"):
        return urllib.parse.urljoin(f"{origin_of(base)}/", cleaned.lstrip("/"))
    return cleaned


def uploads_relative_path(remote_url: str) -> str:
    try:
        pathname = urllib.parse.urlparse(remote_url).path
    except ValueError:
        return ""
    idx = pathname.find(UPLOADS_MARKER)
    if idx == -1:
        return ""
    return urllib.parse.unquote(pathname[idx + len(UPLOADS_MARKER) :].lstrip("/"))


def walk_strings(value: object):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from walk_strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from walk_strings(item)


def extract_upload_urls(data: object, base: str) -> list[str]:
    found: set[str] = set()
    for text in walk_strings(data):
        for match in URL_IN_TEXT_RE.finditer(text):
            remote_url = normalize_remote_url(match.group(0), base)
            if remote_url and UPLOADS_MARKER in remote_url:
                found.add(remote_url)
    return sorted(found)


def local_media_url(relative: str) -> str:
    parts = [urllib.parse.quote(part) for part in relative.split("/") if part]
    return PUBLIC_MEDIA_PREFIX + "/".join(parts)


def download_one(
    remote_url: str,
    media_dir: Path,
    user: str | None,
    password: str | None,
) -> tuple[str, str | None, str | None]:
    relative = uploads_relative_path(remote_url)
    if not relative:
        return remote_url, None, f"uploads パスを解析できません: {remote_url}"
    dest = media_dir.joinpath(*relative.split("/"))
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        raw, _headers = fetch(remote_url, user, password)
        dest.write_bytes(raw)
        return remote_url, local_media_url(relative), None
    except SystemExit as exc:
        return remote_url, None, str(exc)


def rewrite_value(value: object, replacements: list[tuple[str, str]]) -> object:
    if isinstance(value, str):
        result = value
        for remote, local in replacements:
            result = result.replace(remote, local)
            amp_remote = remote.replace("&", "&amp;")
            if amp_remote != remote:
                result = result.replace(amp_remote, local)
            parsed = urllib.parse.urlparse(remote)
            protocol_relative = f"//{parsed.netloc}{parsed.path}"
            result = result.replace(protocol_relative, local)
            if UPLOADS_MARKER in parsed.path:
                result = result.replace(parsed.path, local)
        return result
    if isinstance(value, list):
        return [rewrite_value(item, replacements) for item in value]
    if isinstance(value, dict):
        return {key: rewrite_value(item, replacements) for key, item in value.items()}
    return value


def localize_media(
    data: dict,
    media_dir: Path,
    base: str,
    user: str | None,
    password: str | None,
) -> dict:
    if media_dir.exists():
        shutil.rmtree(media_dir)
    media_dir.mkdir(parents=True, exist_ok=True)

    urls = extract_upload_urls(data, base)
    if not urls:
        print("メディア: 0")
        return data

    url_map: dict[str, str] = {}
    failed = 0
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        futures = [pool.submit(download_one, url, media_dir, user, password) for url in urls]
        for future in as_completed(futures):
            remote_url, local_url, error = future.result()
            if local_url:
                url_map[remote_url] = local_url
            else:
                failed += 1
                print(error or f"ダウンロード失敗: {remote_url}", file=sys.stderr)

    print(f"メディア: success={len(url_map)}, failed={failed}, total={len(urls)}")
    replacements = sorted(url_map.items(), key=lambda item: len(item[0]), reverse=True)
    return rewrite_value(data, replacements)


def main() -> None:
    parser = argparse.ArgumentParser(description="移管用の static.json と media を作る")
    parser.add_argument("--base", required=True, help="例: https://hoge-site.com/wp")
    parser.add_argument("--types", required=True, help="例: posts,movie")
    parser.add_argument("--out", required=True)
    parser.add_argument("--user")
    parser.add_argument("--password")
    args = parser.parse_args()

    data_dir = Path(args.out) / "data"
    media_dir = data_dir / "media"
    data_dir.mkdir(parents=True, exist_ok=True)

    dataset: dict = {"fetchedAt": datetime.now(timezone.utc).isoformat()}
    exported = []
    for post_type in [item.strip() for item in args.types.split(",") if item.strip()]:
        items = export_type(args.base, post_type, args.user, args.password)
        dataset[post_type] = items
        exported.append({"type": post_type, "count": len(items)})
        print(f"{post_type}: {len(items)}")

    dataset = localize_media(dataset, media_dir, args.base, args.user, args.password)
    static_path = data_dir / "static.json"
    static_path.write_text(json.dumps(dataset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"static.json: {static_path}")

    manifest = {
        "base": args.base,
        "source": "oisinbo-ssg-transfer",
        "types": exported,
        "static": str(static_path),
        "media": str(media_dir),
    }
    (Path(args.out) / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
