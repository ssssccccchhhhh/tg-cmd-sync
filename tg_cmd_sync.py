"""tg-cmd-sync — Register Telegram Bot slash commands from a YAML file.

Usage:
    TELEGRAM_BOT_TOKEN=... tg-cmd-sync set <path/to/commands.yaml>
    TELEGRAM_BOT_TOKEN=... tg-cmd-sync list [--scope default|all_private_chats|all_group_chats]
    TELEGRAM_BOT_TOKEN=... tg-cmd-sync clear

YAML format:
    commands:
      - command: sub
        description: Subscribe to a movie
      - command: help
        description: Show help
    scopes:   # optional, defaults to [default, all_private_chats, all_group_chats]
      - default
      - all_group_chats
    bot_token_env: TELEGRAM_BOT_TOKEN   # optional, override which env var holds the token
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import yaml

_API_BASE = "https://api.telegram.org"
_DEFAULT_SCOPES = ["default", "all_private_chats", "all_group_chats"]
_VALID_SCOPES = {
    "default",
    "all_private_chats",
    "all_group_chats",
    "all_chat_administrators",
}


def _api_call(token: str, method: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{_API_BASE}/bot{token}/{method}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Telegram API HTTP {e.code}: {body_text}")


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise SystemExit(f"config not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"config root must be a mapping: {path}")
    return data


def _resolve_token(config: dict[str, Any]) -> str:
    env_name = config.get("bot_token_env", "TELEGRAM_BOT_TOKEN")
    token = os.environ.get(env_name)
    if not token:
        raise SystemExit(f"{env_name} environment variable is required")
    return token


def _validate_scopes(scopes: list[str]) -> list[str]:
    out = []
    for s in scopes:
        if s not in _VALID_SCOPES:
            raise SystemExit(f"invalid scope: {s} (valid: {sorted(_VALID_SCOPES)})")
        out.append(s)
    return out


def cmd_set(args: argparse.Namespace) -> int:
    config = _load_yaml(Path(args.config))
    token = _resolve_token(config)

    raw_commands = config.get("commands")
    if not raw_commands or not isinstance(raw_commands, list):
        raise SystemExit("config.commands must be a non-empty list")

    commands_payload = []
    for i, c in enumerate(raw_commands):
        if not isinstance(c, dict) or "command" not in c or "description" not in c:
            raise SystemExit(
                f"commands[{i}] must have 'command' and 'description' keys"
            )
        commands_payload.append({
            "command": str(c["command"]),
            "description": str(c["description"]),
        })

    scopes = _validate_scopes(config.get("scopes") or _DEFAULT_SCOPES)

    if args.dry_run:
        print(f"[dry-run] token env: {config.get('bot_token_env', 'TELEGRAM_BOT_TOKEN')}")
        print(f"[dry-run] scopes: {scopes}")
        print(f"[dry-run] commands ({len(commands_payload)}):")
        for c in commands_payload:
            print(f"  /{c['command']} — {c['description']}")
        return 0

    for scope in scopes:
        reply = _api_call(token, "setMyCommands", {
            "commands": commands_payload,
            "scope": {"type": scope},
        })
        if not reply.get("ok"):
            raise SystemExit(f"scope={scope} failed: {reply}")
        print(f"✅ scope={scope}: {len(commands_payload)} commands registered")

    print()
    for c in commands_payload:
        print(f"  /{c['command']} — {c['description']}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN environment variable is required")

    scopes = [args.scope] if args.scope else _DEFAULT_SCOPES
    for scope in _validate_scopes(scopes):
        reply = _api_call(token, "getMyCommands", {"scope": {"type": scope}})
        if not reply.get("ok"):
            raise SystemExit(f"scope={scope} failed: {reply}")
        result = reply.get("result", [])
        print(f"── scope={scope} ({len(result)} commands) ──")
        for c in result:
            print(f"  /{c['command']} — {c.get('description', '')}")
        print()
    return 0


def cmd_clear(args: argparse.Namespace) -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN environment variable is required")

    scopes = [args.scope] if args.scope else _DEFAULT_SCOPES
    for scope in _validate_scopes(scopes):
        if args.dry_run:
            print(f"[dry-run] would clear scope={scope}")
            continue
        reply = _api_call(token, "deleteMyCommands", {"scope": {"type": scope}})
        if not reply.get("ok"):
            raise SystemExit(f"scope={scope} failed: {reply}")
        print(f"🗑  scope={scope}: cleared")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="tg-cmd-sync",
        description="Register Telegram Bot slash commands from a YAML file.",
    )
    sub = parser.add_subparsers(dest="action", required=True)

    p_set = sub.add_parser("set", help="Register commands from a YAML config")
    p_set.add_argument("config", help="Path to commands YAML file")
    p_set.add_argument("--dry-run", action="store_true", help="Print payload without calling API")
    p_set.set_defaults(func=cmd_set)

    p_list = sub.add_parser("list", help="List currently registered commands")
    p_list.add_argument("--scope", help="Limit to a single scope")
    p_list.set_defaults(func=cmd_list)

    p_clear = sub.add_parser("clear", help="Delete registered commands from scope(s)")
    p_clear.add_argument("--scope", help="Limit to a single scope")
    p_clear.add_argument("--dry-run", action="store_true", help="Print actions without calling API")
    p_clear.set_defaults(func=cmd_clear)

    args = parser.parse_args()
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
