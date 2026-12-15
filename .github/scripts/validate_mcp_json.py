#!/usr/bin/env python3
"""Require MCP JSON (and plugin.json mcpServers) to use allowed AdvisorPPC URLs.

Scans every *mcp*.json as a full mcpServers document. Also scans every
plugin.json: if it declares mcpServers (path, inline object, or array), the
value must be the documented shape and every URL must be an allowed host/path.
Wrong URL or wrong shape fails. A Cursor plugin manifest without mcpServers
must still have mcp.json at the plugin root (Cursor's default discovery).
"""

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
PLUGIN_JSON_NAME = "plugin.json"
CURSOR_PLUGIN_DIR = ".cursor-plugin"
CLAUDE_PLUGIN_DIR = ".claude-plugin"
# Cursor docs: mcpServers is a path, an inline server map, or an array of either.
# https://cursor.com/docs/reference/plugins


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


def required_lane_path(source: Path | None) -> str | None:
    """Pin Claude Code and Cursor configs to their own MCP paths."""
    if source is None:
        return None
    if source.name == ".mcp.json":
        return "/claude"
    if source.name == "mcp.json":
        return "/mcp"
    return None


def describe_url_error(url: str, text: str, loc: str, source: Path | None) -> str:
    line = line_of_needle(text, url)
    where = f":{line}" if line else ""
    if not allowed_mcp_url(url):
        return f"{loc}{where} is {url!r}; allowed: {allowed_url_display()}"
    required = required_lane_path(source)
    if required is not None and urlparse(url).path != required:
        name = source.name if source is not None else "this file"
        return f"{loc}{where} is {url!r}; {name} must use path {required}"
    return ""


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


def find_plugin_json_files(root: Path) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name != ".git"]
        for name in filenames:
            if name == PLUGIN_JSON_NAME:
                found.append(Path(dirpath) / name)
    return sorted(found)


def plugin_root_for_manifest(manifest: Path) -> Path:
    if manifest.parent.name == CURSOR_PLUGIN_DIR:
        return manifest.parent.parent
    return manifest.parent


def is_cursor_plugin_manifest(path: Path) -> bool:
    return path.name == PLUGIN_JSON_NAME and path.parent.name == CURSOR_PLUGIN_DIR


def is_agent_plugin_manifest(path: Path) -> bool:
    return path.name == PLUGIN_JSON_NAME and path.parent.name not in {
        CURSOR_PLUGIN_DIR,
        CLAUDE_PLUGIN_DIR,
    }


def validate_document(
    data: Any,
    text: str,
    prefix: str = "",
    source: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    loc = f"{prefix}: " if prefix else ""
    if not isinstance(data, dict):
        errors.append(f"{loc}top level must be a JSON object")
        return errors
    if "mcpServers" not in data:
        errors.append(f"{loc}missing mcpServers wrapper")
        return errors
    servers = data["mcpServers"]
    if not isinstance(servers, dict) or not servers:
        errors.append(f"{loc}mcpServers must be a non-empty object")
        return errors
    checked_urls: set[str] = set()
    for name, config in servers.items():
        item = f"{loc}mcpServers.{name}"
        if not isinstance(config, dict):
            errors.append(f"{item} must be an object")
            continue
        url = config.get("url")
        if not isinstance(url, str) or not url:
            errors.append(f"{item}.url is required")
            continue
        checked_urls.add(url)
        message = describe_url_error(url, text, f"{item}.url", source)
        if message:
            errors.append(message)
    for value in iter_strings(data):
        if value in checked_urls:
            continue
        if not is_absolute_http_url(value):
            continue
        message = describe_url_error(value, text, f"{loc}disallowed URL", source)
        if message:
            errors.append(message)
    return errors


def _unsafe_config_path(relative: str) -> str | None:
    if not relative or not relative.strip():
        return "mcpServers path is empty"
    if relative.startswith("/") or (len(relative) > 1 and relative[1] == ":"):
        return "mcpServers path must be relative (no absolute paths)"
    parts = Path(relative).parts
    if ".." in parts:
        return "mcpServers path must not contain .."
    return None


def _is_server_map(value: dict) -> bool:
    return bool(value) and all(isinstance(item, dict) for item in value.values())


def validate_mcp_servers_field(
    value: Any,
    text: str,
    manifest: Path,
    root: Path,
    field: str = "mcpServers",
) -> list[str]:
    """Validate plugin.json mcpServers: path | inline object | array of either."""
    errors: list[str] = []
    plugin_root = plugin_root_for_manifest(manifest)

    if isinstance(value, str):
        unsafe = _unsafe_config_path(value)
        if unsafe:
            errors.append(f"{manifest}: {field}: {unsafe}")
            return errors
        target = (plugin_root / value).resolve()
        try:
            target.relative_to(root.resolve())
        except ValueError:
            errors.append(f"{manifest}: {field}: path escapes the repository")
            return errors
        if not target.is_file():
            errors.append(f"{manifest}: {field} path {value!r} does not exist")
            return errors
        return validate_file(target)

    if isinstance(value, list):
        if not value:
            errors.append(f"{manifest}: {field} array must not be empty")
            return errors
        for index, item in enumerate(value):
            errors.extend(
                validate_mcp_servers_field(
                    item, text, manifest, root, field=f"{field}[{index}]"
                )
            )
        return errors

    if isinstance(value, dict):
        if "mcpServers" in value:
            return [
                f"{manifest}: {message}" if not message.startswith(str(manifest)) else message
                for message in validate_document(value, text, prefix=str(manifest))
            ]
        if _is_server_map(value):
            wrapped = {"mcpServers": value}
            return [
                f"{manifest}: {message}" if not message.startswith(str(manifest)) else message
                for message in validate_document(wrapped, text, prefix=str(manifest))
            ]
        errors.append(
            f"{manifest}: {field} has the wrong shape; expected a path string, "
            "an inline mcpServers document, a map of named servers, or an array of those"
        )
        return errors

    errors.append(
        f"{manifest}: {field} has the wrong shape; expected a path string, "
        "an inline object, or an array"
    )
    return errors


def validate_plugin_json(path: Path, root: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"{path}: {exc}"]
    if not isinstance(data, dict):
        return [f"{path}: top level must be a JSON object"]
    errors: list[str] = []
    if "mcpServers" in data:
        errors.extend(validate_mcp_servers_field(data["mcpServers"], text, path, root))
        return errors
    if is_cursor_plugin_manifest(path) or is_agent_plugin_manifest(path):
        mcp_json = plugin_root_for_manifest(path) / "mcp.json"
        if not mcp_json.is_file():
            errors.append(
                f"{path}: mcpServers is unset, so Cursor discovers MCP from "
                "mcp.json at the plugin root "
                "(https://cursor.com/docs/reference/plugins); mcp.json is missing"
            )
    return errors


def validate_file(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"{path}: {exc}"]
    return [
        f"{path}: {message}" if not message.startswith(str(path)) else message
        for message in validate_document(data, text, prefix=str(path), source=path)
    ]


def validate_root(root: Path) -> list[str]:
    mcp_files = find_mcp_json_files(root)
    plugin_files = find_plugin_json_files(root)
    if not mcp_files and not plugin_files:
        return [f"{root}: no {MCP_FILENAME_GLOB} or {PLUGIN_JSON_NAME} files found"]
    errors: list[str] = []
    for path in mcp_files:
        errors.extend(validate_file(path))
    for path in plugin_files:
        errors.extend(validate_plugin_json(path, root))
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
                "type": "http",
                "url": "https://mcp.advisorppc.com/mcp",
            }
        }
    }
    cursor_plugin = {
        "name": "advisorppc",
        "version": "0.3.8",
        "description": "test",
    }
    expect_ok("claude wrapper", {".mcp.json": claude})
    expect_ok("cursor root mcp.json", {"mcp.json": cursor})
    expect_ok(
        "cursor plugin default discovery",
        {
            "mcp.json": cursor,
            ".cursor-plugin/plugin.json": cursor_plugin,
            ".mcp.json": claude,
        },
    )
    expect_ok(
        "claude plugin.json without mcpServers",
        {".mcp.json": claude, ".claude-plugin/plugin.json": cursor_plugin},
    )
    expect_ok(
        "plugin.json mcpServers path",
        {
            "mcp.json": cursor,
            ".cursor-plugin/plugin.json": {**cursor_plugin, "mcpServers": "./mcp.json"},
        },
    )
    expect_ok(
        "plugin.json inline server map",
        {
            ".mcp.json": claude,
            ".cursor-plugin/plugin.json": {
                **cursor_plugin,
                "mcpServers": {
                    "advisorppc": {"url": "https://mcp.advisorppc.com/mcp"}
                },
            },
        },
    )
    expect_ok(
        "plugin.json inline mcpServers document",
        {
            ".mcp.json": claude,
            ".cursor-plugin/plugin.json": {
                **cursor_plugin,
                "mcpServers": cursor,
            },
        },
    )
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
            "mcp.json": {
                "mcpServers": {
                    "advisorppc": {"url": "https://mcp.advisorppc.com/connector"}
                }
            }
        },
        "/connector",
    )
    expect_fail(
        ".mcp.json must use /claude",
        {
            ".mcp.json": {
                "mcpServers": {
                    "advisorppc": {
                        "type": "http",
                        "url": "https://mcp.advisorppc.com/mcp",
                    }
                }
            }
        },
        ".mcp.json must use path /claude",
    )
    expect_fail(
        "mcp.json must use /mcp",
        {
            "mcp.json": {
                "mcpServers": {
                    "advisorppc": {
                        "type": "http",
                        "url": "https://mcp.advisorppc.com/claude",
                    }
                }
            }
        },
        "mcp.json must use path /mcp",
    )
    expect_fail(
        "cursor plugin missing mcp.json",
        {".cursor-plugin/plugin.json": cursor_plugin},
        "mcp.json is missing",
    )
    expect_fail(
        "plugin.json inline wrong URL",
        {
            ".mcp.json": claude,
            ".cursor-plugin/plugin.json": {
                **cursor_plugin,
                "mcpServers": {
                    "advisorppc": {"url": "https://mcp.advisorppc.com/connector"}
                },
            },
        },
        "/connector",
    )
    expect_fail(
        "plugin.json inline wrong shape",
        {
            ".mcp.json": claude,
            ".cursor-plugin/plugin.json": {
                **cursor_plugin,
                "mcpServers": 12,
            },
        },
        "wrong shape",
    )
    expect_fail(
        "plugin.json inline object wrong shape",
        {
            ".mcp.json": claude,
            ".cursor-plugin/plugin.json": {
                **cursor_plugin,
                "mcpServers": {"url": "https://mcp.advisorppc.com/mcp"},
            },
        },
        "wrong shape",
    )
    expect_fail(
        "plugin.json path does not exist",
        {
            ".mcp.json": claude,
            ".cursor-plugin/plugin.json": {
                **cursor_plugin,
                "mcpServers": "./missing-mcp.json",
            },
        },
        "does not exist",
    )
    expect_fail(
        "plugin.json path traversal",
        {
            ".mcp.json": claude,
            ".cursor-plugin/plugin.json": {
                **cursor_plugin,
                "mcpServers": "../secrets.json",
            },
        },
        "must not contain ..",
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
    mcp_files = find_mcp_json_files(root)
    plugin_files = find_plugin_json_files(root)
    for path in mcp_files:
        print(f"ok {path.relative_to(root)}")
    for path in plugin_files:
        print(f"ok {path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
