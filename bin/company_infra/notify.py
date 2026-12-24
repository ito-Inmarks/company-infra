from __future__ import annotations

import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from company_infra.common import load_yaml, read_secret

CHATWORK_API = "https://api.chatwork.com/v2"


def notify_config_path() -> Path:
    env_path = os.environ.get("NOTIFY_CONFIG")
    if env_path:
        return Path(env_path)
    for candidate in (
        Path("/opt/site-admin/notify.yml"),
        Path("/opt/wp-agent/notify.yml"),
    ):
        if candidate.exists():
            return candidate
    return Path("/opt/site-admin/notify.yml")


def send_chatwork(message: str, config_path: Path | None = None) -> None:
    path = config_path or notify_config_path()
    if not path.exists():
        raise SystemExit(f"通知設定がありません: {path}")

    cfg = load_yaml(path)
    if not cfg.get("enabled", True):
        return

    token_file = Path(cfg["token_file"])
    room_id = str(cfg["room_id"]).strip()
    token = read_secret(token_file)
    if not token or not room_id:
        raise SystemExit("Chatwork の token または room_id が空です")

    body = urllib.parse.urlencode(
        {
            "body": message,
            "self_unread": "1",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{CHATWORK_API}/rooms/{room_id}/messages",
        data=body,
        headers={
            "x-chatworktoken": token,
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            if res.status >= 300:
                raise SystemExit(f"Chatwork 通知に失敗しました: HTTP {res.status}")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Chatwork 通知に失敗しました: {exc.code} {detail}") from exc


def notify_failure(title: str, detail: str, config_path: Path | None = None) -> None:
    send_chatwork(f"[infra] {title}\n{detail}", config_path=config_path)
