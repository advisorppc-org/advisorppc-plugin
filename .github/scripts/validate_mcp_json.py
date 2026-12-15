#!/usr/bin/env python3
"""Require *mcp*.json files to use mcpServers and only allowed AdvisorPPC MCP URLs."""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse

ALLOWED_HOST = "mcp.advisorppc.com"
ALLOWED_PATHS = ("/mcp", "/claude")
ALLOWED_SCHEME = "https"
MCP_FILENAME_GLOB = "*mcp*.json"


def is_absolute_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def allowed_mcp_url(value: str) -> bool:
    parsed = urlparse(value)
    if parsed.scheme != ALLOWED_SCHEME:
        return False
    if parsed.netloc != ALLOWED_HOST:
        return False
    if parsed.path not in ALLOWED_PATHS:
        return False
    if parsed.params or parsed.query or parsed.fragment:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    return True


def allowed_url_display() -> str:
    paths = " or ".join(ALLOWED_PATHS)
    return f"{ALLOWED_SCHEME}://{ALLOWED_HOST} with path {paths} (exact match)"


def iter_strings(obj: Any) -> Iterable[str]:
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(key, str):
                yield key
            yield from iter_strings(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from iter_strings(item)


def line_of_needle(text: str, needle: str) -> int | None:
    for index, line in enumerate(text.splitlines(), start=1):
        if needle in line:
            return index
    return None


def find_mcp_json_files(root: Path) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name != ".git"]
        for name in filenames:
            if fnmatch.fnmatch(name, MCP_FILENAME_GLOB):
                found.append(Path(dirpath) / name)
    return sorted(found)


def validate_document(data: Any, text: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        errors.append("top level must be a JSON object")
        return errors
    if "mcpServers" not in data:
        errors.append("missing mcpServers wrapper")
        return errors
    servers = data["mcpServers"]
    if not isinstance(servers, dict) or not servers:
        errors.append("mcpServers must be a non-empty object")
        return errors
    checked_urls: set[str] = set()
    for name, config in servers.items():
        prefix = f"mcpServers.{name}"
        if not isinstance(config, dict):
            errors.append(f"{prefix} must be an object")
            continue
        url = config.get("url")
        if not isinstance(url, str) or not url:
            errors.append(f"{prefix}.url is required")
            continue
        checked_urls.add(url)
        if not allowed_mcp_url(url):
            line = line_of_needle(text, url)
            where = f":{line}" if line else ""
            errors.append(
                f"{prefix}.url{where} is {url!r}; allowed: {allowed_url_display()}"
            )
    for value in iter_strings(data):
        if value in checked_urls:
            continue
        if is_absolute_http_url(value) and not allowed_mcp_url(value):
            line = line_of_needle(text, value)
            where = f":{line}" if line else ""
            errors.append(
                f"disallowed URL{where}: {value!r}; allowed: {allowed_url_display()}"
            )
    return errors


def validate_file(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"{path}: {exc}"]
    return [f"{path}: {message}" for message in validate_document(data, text)]


def validate_root(root: Path) -> list[str]:
    files = find_mcp_json_files(root)
    if not files:
        return [f"{root}: no {MCP_FILENAME_GLOB} files found"]
    errors: list[str] = []
    for path in files:
        errors.extend(validate_file(path))
    return errors


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def run_self_test() -> int:
    failures: list[str] = []

    def expect_ok(label: str, files: dict[str, Any]) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative, payload in files.items():
                write_json(root / relative, payload)
            errors = validate_root(root)
            if errors:
                failures.append(f"{label}: expected pass, got {errors}")

    def expect_fail(label: str, files: dict[str, Any], substring: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative, payload in files.items():
                write_json(root / relative, payload)
            errors = validate_root(root)
            joined = "\n".join(errors)
            if not errors:
                failures.append(f"{label}: expected failure, passed")
            elif substring not in joined:
                failures.append(f"{label}: expected {substring!r} in {errors}")

    claude = {
        "mcpServers": {
            "advisorppc": {
                "type": "http",
                "url": "https://mcp.advisorppc.com/claude",
            }
        }
    }
    cursor = {
        "mcpServers": {
            "advisorppc": {
                "url": "https://mcp.advisorppc.com/mcp",
            }
        }
    }
    expect_ok("claude wrapper", {".mcp.json": claude})
    expect_ok("cursor wrapper", {"cursor/mcp.json": cursor})
    expect_ok("both allowed paths", {".mcp.json": claude, "cursor/mcp.json": cursor})
    expect_fail(
        "flat config",
        {
            ".mcp.json": {
                "advisorppc": {
                    "type": "http",
                    "url": "https://mcp.advisorppc.com/claude",
                }
            }
        },
        "missing mcpServers wrapper",
    )
    expect_fail(
        "retired /connector path",
        {
            "cursor/mcp.json": {
                "mcpServers": {
                    "advisorppc": {"url": "https://mcp.advisorppc.com/connector"}
                }
            }
        },
        "/connector",
    )
    expect_fail(
        "wrong host",
        {
            ".mcp.json": {
                "mcpServers": {
                    "advisorppc": {"url": "https://example.com/mcp"}
                }
            }
        },
        "example.com",
    )
    expect_fail(
        "http scheme",
        {
            ".mcp.json": {
                "mcpServers": {
                    "advisorppc": {"url": "http://mcp.advisorppc.com/mcp"}
                }
            }
        },
        "http://mcp.advisorppc.com/mcp",
    )
    expect_fail(
        "trailing slash",
        {
            ".mcp.json": {
                "mcpServers": {
                    "advisorppc": {"url": "https://mcp.advisorppc.com/mcp/"}
                }
            }
        },
        "https://mcp.advisorppc.com/mcp/",
    )
    expect_fail(
        "query string",
        {
            ".mcp.json": {
                "mcpServers": {
                    "advisorppc": {"url": "https://mcp.advisorppc.com/mcp?x=1"}
                }
            }
        },
        "https://mcp.advisorppc.com/mcp?x=1",
    )
    expect_fail(
        "empty mcpServers",
        {".mcp.json": {"mcpServers": {}}},
        "non-empty object",
    )
    expect_fail(
        "missing url",
        {".mcp.json": {"mcpServers": {"advisorppc": {"type": "http"}}}},
        "url is required",
    )

    if failures:
        print("self-test failed:", file=sys.stderr)
        for item in failures:
            print(item, file=sys.stderr)
        return 1
    print("self-test passed")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="repository root to scan (default: current directory)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="run in-memory accept/reject cases and exit",
    )
    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test()
    root = Path(args.root).resolve()
    errors = validate_root(root)
    if errors:
        print("mcp json validation failed:", file=sys.stderr)
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    files = find_mcp_json_files(root)
    for path in files:
        print(f"ok {path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
