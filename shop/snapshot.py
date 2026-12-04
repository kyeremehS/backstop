# shop/snapshot.py
#
# Snapshot and rollback of the shop's mutable config state (SPEC section 3,
# Phase 1 requirement). Two surfaces exist today:
#   1. flagd flags file (demo.flagd.json) - hot-reloaded by the flagd service
#   2. valkey-cart memory config (maxmemory, maxmemory-policy)
#
# Usage:
#   uv run python shop/snapshot.py save baseline
#   uv run python shop/snapshot.py restore baseline
#   uv run python shop/snapshot.py list
#
# The demo checkout lives in a sibling folder; adjust DEMO_DIR if the layout
# changes.

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent.parent.parent / "opentelemetry-demo"
FLAGD_FILE = DEMO_DIR / "src" / "flagd" / "demo.flagd.json"
SNAPSHOT_DIR = Path(__file__).resolve().parent / "snapshots"

VALKEY_CONFIG_KEYS = ["maxmemory", "maxmemory-policy"]


def _valkey_get(key: str) -> str:
    out = subprocess.run(
        ["docker", "exec", "valkey-cart", "valkey-cli", "-c", "CONFIG", "GET", key],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    if len(lines) < 2:
        raise RuntimeError(f"unexpected valkey CONFIG GET output for {key}: {out!r}")
    return lines[-1]


def _valkey_set(key: str, value: str) -> None:
    subprocess.run(
        ["docker", "exec", "valkey-cart", "valkey-cli", "-c", "CONFIG", "SET", key, value],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )


def save(name: str) -> Path:
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_file = SNAPSHOT_DIR / f"{name}.flagd.json"
    shutil.copyfile(FLAGD_FILE, snapshot_file)
    valkey_state = {key: _valkey_get(key) for key in VALKEY_CONFIG_KEYS}
    meta = {
        "name": name,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "valkey": valkey_state,
        "flagd_file": snapshot_file.name,
    }
    meta_file = SNAPSHOT_DIR / f"{name}.meta.json"
    meta_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"saved snapshot {name!r}: {meta_file}")
    return meta_file


def restore(name: str) -> None:
    meta_file = SNAPSHOT_DIR / f"{name}.meta.json"
    snapshot_file = SNAPSHOT_DIR / f"{name}.flagd.json"
    if not meta_file.exists() or not snapshot_file.exists():
        raise FileNotFoundError(f"snapshot {name!r} not found in {SNAPSHOT_DIR}")
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    shutil.copyfile(snapshot_file, FLAGD_FILE)
    for key, value in meta["valkey"].items():
        _valkey_set(key, value)
    print(f"restored snapshot {name!r}: flagd file + valkey {meta['valkey']}")


def list_snapshots() -> None:
    if not SNAPSHOT_DIR.exists():
        print("(no snapshots)")
        return
    for meta_file in sorted(SNAPSHOT_DIR.glob("*.meta.json")):
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        print(f"{meta['name']:<20} {meta['created_at']}  valkey={meta['valkey']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="shop config snapshot/rollback")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_save = sub.add_parser("save")
    p_save.add_argument("name")
    p_restore = sub.add_parser("restore")
    p_restore.add_argument("name")
    sub.add_parser("list")
    args = parser.parse_args(argv)
    if args.cmd == "save":
        save(args.name)
    elif args.cmd == "restore":
        restore(args.name)
    else:
        list_snapshots()
    return 0


if __name__ == "__main__":
    sys.exit(main())
