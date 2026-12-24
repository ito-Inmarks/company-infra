from __future__ import annotations

import json
import os
import re
import secrets
import string
import subprocess
from pathlib import Path

import yaml

HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$")


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"設定ファイルが不正です: {path}")
    return data


def run(
    cmd: list[str],
    cwd: Path | None = None,
    check: bool = True,
    env: dict | None = None,
) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, check=check, text=True, capture_output=True, env=env)


def ensure_dir(path: Path, mode: int = 0o755) -> None:
    path.mkdir(parents=True, exist_ok=True)
    os.chmod(path, mode)


def random_token(length: int = 20) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def host_slug(host: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", host.lower()).strip("-")


def db_ident(host: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", host.lower()).strip("_")
    return slug[:48]


def validate_host(host: str) -> str:
    value = host.strip().lower()
    if not HOST_RE.match(value):
        raise SystemExit(f"ホスト名が不正です: {host}")
    return value


def render_template(template_path: Path, dest: Path, values: dict) -> None:
    from jinja2 import Environment, FileSystemLoader, StrictUndefined

    env = Environment(
        loader=FileSystemLoader(str(template_path.parent)),
        undefined=StrictUndefined,
        autoescape=False,
        keep_trailing_newline=True,
    )
    rendered = env.get_template(template_path.name).render(**values)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(rendered, encoding="utf-8")


def write_secret(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value + "\n", encoding="utf-8")
    os.chmod(path, 0o600)


def read_secret(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def log_event(log_dir: Path, event: dict) -> None:
    ensure_dir(log_dir, 0o750)
    line = json.dumps(event, ensure_ascii=False)
    with (log_dir / "site-admin.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
