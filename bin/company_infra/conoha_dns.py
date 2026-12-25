from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from company_infra.common import load_yaml


def load_credentials(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"ConoHa API 設定がありません: {path}")
    data = load_yaml(path)
    region = str(data.get("region", "c3j1")).strip() or "c3j1"
    tenant_id = str(data.get("tenant_id", "")).strip()
    user_id = str(data.get("user_id", "")).strip()
    user_name = str(data.get("user_name", "")).strip()
    password = str(data.get("password", "")).strip()
    if not tenant_id or not password or not (user_id or user_name):
        raise SystemExit("ConoHa API の tenant_id、user、password を入れてください")
    return {
        "region": region,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "user_name": user_name,
        "password": password,
    }


def _request(url: str, method: str, headers: dict, payload: dict | None = None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            raw = res.read().decode("utf-8")
            parsed = json.loads(raw) if raw else {}
            return res.status, res.headers, parsed
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"ConoHa API が失敗しました: {exc.code} {detail}") from exc


def issue_token(creds: dict) -> str:
    user = {"password": creds["password"]}
    if creds["user_id"]:
        user["id"] = creds["user_id"]
    else:
        user["name"] = creds["user_name"]
    payload = {
        "auth": {
            "identity": {"methods": ["password"], "password": {"user": user}},
            "scope": {"project": {"id": creds["tenant_id"]}},
        }
    }
    status, headers, _ = _request(
        f"https://identity.{creds['region']}.conoha.io/v3/auth/tokens",
        "POST",
        {"Accept": "application/json", "Content-Type": "application/json"},
        payload,
    )
    token = headers.get("X-Subject-Token")
    if status >= 300 or not token:
        raise SystemExit("ConoHa API トークンを取れませんでした")
    return token


def dns_base(creds: dict) -> str:
    return f"https://dns-service.{creds['region']}.conoha.io"


def list_domains(creds: dict, token: str) -> list[dict]:
    domains: list[dict] = []
    offset = 0
    while True:
        _, _, data = _request(
            f"{dns_base(creds)}/v1/domains?limit=100&offset={offset}",
            "GET",
            {"Accept": "application/json", "X-Auth-Token": token},
        )
        chunk = data.get("domains") or []
        domains.extend(chunk)
        if len(chunk) < 100:
            return domains
        offset += 100


def find_zone(domains: list[dict], host: str) -> dict:
    target = host.strip(".").lower()
    matched = None
    matched_len = -1
    for domain in domains:
        name = str(domain.get("name", "")).strip(".").lower()
        if target == name or target.endswith("." + name):
            if len(name) > matched_len:
                matched = domain
                matched_len = len(name)
    if not matched:
        raise SystemExit(f"ConoHa DNS にゾーンがありません: {host}")
    return matched


def list_records(creds: dict, token: str, domain_id: str) -> list[dict]:
    records: list[dict] = []
    offset = 0
    while True:
        _, _, data = _request(
            f"{dns_base(creds)}/v1/domains/{domain_id}/records?limit=100&offset={offset}",
            "GET",
            {"Accept": "application/json", "X-Auth-Token": token},
        )
        chunk = data.get("records") or []
        records.extend(chunk)
        if len(chunk) < 100:
            return records
        offset += 100


def create_txt(creds: dict, token: str, domain_id: str, name: str, value: str) -> None:
    _request(
        f"{dns_base(creds)}/v1/domains/{domain_id}/records",
        "POST",
        {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Auth-Token": token,
        },
        {"name": name, "type": "TXT", "data": value},
    )


def delete_record(creds: dict, token: str, domain_id: str, record_id: str) -> None:
    _request(
        f"{dns_base(creds)}/v1/domains/{domain_id}/records/{record_id}",
        "DELETE",
        {"Accept": "application/json", "X-Auth-Token": token},
    )


def challenge_name(domain: str) -> str:
    host = domain[2:] if domain.startswith("*.") else domain
    return f"_acme-challenge.{host.strip('.')}."


def wait_for_txt(name: str, value: str, timeout: int = 180) -> None:
    import subprocess

    fqdn = name.rstrip(".")
    deadline = time.time() + timeout
    while time.time() < deadline:
        result = subprocess.run(
            ["dig", "+short", "TXT", fqdn],
            text=True,
            capture_output=True,
        )
        answers = result.stdout.replace('"', "")
        if value in answers:
            return
        time.sleep(5)
    raise SystemExit(f"TXT の伝播を確認できませんでした: {fqdn}")
