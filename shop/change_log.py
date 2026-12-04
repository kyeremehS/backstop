# shop/change_log.py
#
# Append-only change log for the shop environment (SPEC section 3).
# Fault scripts and apply.py both append entries here. Not part of the
# backstop package (shop/ is excluded from the wheel).
#
# Usage:
#   uv run python shop/change_log.py append --service payment --kind flag_flip \
#       --target paymentFailure --from off --to 100% --description "..." \
#       [--source fault_script|agent|human]
#   uv run python shop/change_log.py list [--limit 20]
#
# Each line of changes.jsonl is one JSON object.

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

CHANGE_LOG_PATH = Path(__file__).resolve().parent / "changes.jsonl"

JsonEntry = dict[str, Any]


def next_id(path: Path) -> str:
    if not path.exists():
        return "chg-0001"
    last = 0
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            try:
                last = max(last, int(entry["id"].removeprefix("chg-")))
            except (KeyError, ValueError):
                continue
    return f"chg-{last + 1:04d}"


def append(
    *,
    service: str,
    kind: str,
    target: str,
    old: str,
    new: str,
    description: str,
    source: str = "fault_script",
) -> JsonEntry:
    path = CHANGE_LOG_PATH
    entry = {
        "id": next_id(path),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "service": service,
        "kind": kind,
        "target": target,
        "old_value": old,
        "new_value": new,
        "description": description,
        "source": source,
        "reverted": False,
    }
    entry["entry_hash"] = hashlib.sha256(
        json.dumps(entry, sort_keys=True).encode()
    ).hexdigest()[:16]
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def list_entries(limit: int | None = None) -> list[JsonEntry]:
    if not CHANGE_LOG_PATH.exists():
        return []
    entries = [
        json.loads(line)
        for line in CHANGE_LOG_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return entries[-limit:] if limit else entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="shop change log")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_append = sub.add_parser("append")
    p_append.add_argument("--service", required=True)
    p_append.add_argument("--kind", required=True, help="flag_flip|config_edit|deploy")
    p_append.add_argument("--target", required=True)
    p_append.add_argument("--from", dest="old", required=True)
    p_append.add_argument("--to", dest="new", required=True)
    p_append.add_argument("--description", required=True)
    p_append.add_argument("--source", default="fault_script")

    p_list = sub.add_parser("list")
    p_list.add_argument("--limit", type=int, default=None)

    args = parser.parse_args(argv)
    if args.cmd == "append":
        entry = append(
            service=args.service,
            kind=args.kind,
            target=args.target,
            old=args.old,
            new=args.new,
            description=args.description,
            source=args.source,
        )
        print(json.dumps(entry, indent=2))
    else:
        entries = list_entries(args.limit)
        if not entries:
            print("(empty)")
        for entry in entries:
            status = "REVERTED" if entry["reverted"] else "active  "
            print(
                f"{entry['id']}  {entry['timestamp']}  {status}  "
                f"{entry['service']:<18} {entry['kind']:<10} "
                f"{entry['target']}: {entry['old_value']} -> {entry['new_value']}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
