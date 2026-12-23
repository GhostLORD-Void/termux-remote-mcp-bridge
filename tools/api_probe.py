#!/usr/bin/env python3
"""Small, dependency-free API client for Termux.

Examples:
  python tools/api_probe.py GET https://httpbin.org/get
  API_TOKEN='...' python tools/api_probe.py GET https://api.example.com/me --bearer-env API_TOKEN
  python tools/api_probe.py POST https://httpbin.org/post --json '{"ok":true}'
  python tools/api_probe.py GET http://127.0.0.1:8000/health --allow-http
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

EXIT_USAGE = 2
EXIT_NETWORK = 3
EXIT_HTTP = 4


def parse_headers(items: list[str]) -> dict[str, str]:
    headers: dict[str, str] = {}
    for item in items:
        if ":" not in item:
            raise ValueError(f"Invalid header {item!r}; expected Name:Value")
        name, value = item.split(":", 1)
        name, value = name.strip(), value.strip()
        if not name or any(c in name for c in "\r\n:") or any(c in value for c in "\r\n"):
            raise ValueError("Header contains an invalid name or newline")
        headers[name] = value
    return headers


def validate_url(raw: str, allow_http: bool) -> str:
    parsed = urllib.parse.urlsplit(raw)
    allowed = {"https"} | ({"http"} if allow_http else set())
    if parsed.scheme.lower() not in allowed:
        raise ValueError("URL must use HTTPS (HTTP requires --allow-http)")
    if not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("URL must include a host and must not contain embedded credentials")
    if parsed.fragment:
        raise ValueError("URL fragments are not sent to servers; remove the fragment")
    return raw


def render_body(raw: bytes, content_type: str) -> str:
    text = raw.decode("utf-8", errors="replace")
    if "json" in content_type.lower():
        try:
            return json.dumps(json.loads(text), indent=2, ensure_ascii=False)
        except json.JSONDecodeError:
            pass
    return text


def run(args: argparse.Namespace) -> int:
    try:
        url = validate_url(args.url, args.allow_http)
        headers = parse_headers(args.header)
        if args.bearer_env:
            token = os.environ.get(args.bearer_env)
            if not token:
                raise ValueError(f"Environment variable {args.bearer_env!r} is not set")
            headers["Authorization"] = f"Bearer {token}"
        payload: bytes | None = None
        if args.json_body is not None:
            payload = json.dumps(json.loads(args.json_body), separators=(",", ":")).encode()
            headers.setdefault("Content-Type", "application/json")
        headers.setdefault("Accept", "application/json, text/plain, */*")
        request = urllib.request.Request(url, data=payload, headers=headers, method=args.method)
        opener = urllib.request.build_opener()
        try:
            response = opener.open(request, timeout=args.timeout)
            status = response.status
            content_type = response.headers.get("Content-Type", "")
            body = response.read(args.max_bytes + 1)
        except urllib.error.HTTPError as exc:
            status = exc.code
            content_type = exc.headers.get("Content-Type", "")
            body = exc.read(args.max_bytes + 1)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"network error: {exc}", file=sys.stderr)
            return EXIT_NETWORK
        if len(body) > args.max_bytes:
            print(f"response exceeds --max-bytes ({args.max_bytes}); output truncated", file=sys.stderr)
            body = body[:args.max_bytes]
        print(f"HTTP {status}")
        print(render_body(body, content_type))
        return 0 if 200 <= status < 400 else EXIT_HTTP
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"usage error: {exc}", file=sys.stderr)
        return EXIT_USAGE


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Minimal HTTPS-first API probe for Termux")
    parser.add_argument("method", choices=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"])
    parser.add_argument("url")
    parser.add_argument("--header", action="append", default=[], metavar="NAME:VALUE")
    parser.add_argument("--bearer-env", help="environment variable containing a bearer token")
    parser.add_argument("--json", dest="json_body", help="JSON request body")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--max-bytes", type=int, default=1_048_576)
    parser.add_argument("--allow-http", action="store_true", help="allow plaintext HTTP for localhost/dev only")
    return parser


if __name__ == "__main__":
    parsed = build_parser().parse_args()
    if parsed.timeout <= 0 or parsed.max_bytes <= 0:
        print("usage error: timeout and max-bytes must be positive", file=sys.stderr)
        raise SystemExit(EXIT_USAGE)
    raise SystemExit(run(parsed))
