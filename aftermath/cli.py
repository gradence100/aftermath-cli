"""aftermath CLI - record and learn from incidents."""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path


DEFAULT_DIR = ".aftermath"
RECORDS_DIR = "records"
TAGS_FILE = "tags.json"


def _ensure_dirs(store_dir):
    """Create storage directories if they don't exist."""
    records_path = Path(store_dir) / RECORDS_DIR
    records_path.mkdir(parents=True, exist_ok=True)
    return records_path


def _record_path(store_dir, record_id):
    return Path(store_dir) / RECORDS_DIR / f"{record_id}.md"


def _next_id(records_path):
    existing = [p.stem for p in records_path.glob("*.md") if p.stem.isdigit()]
    if not existing:
        return "001"
    return f"{max(int(e) for e in existing) + 1:03d}"


def _load_tags(store_dir):
    tags_path = Path(store_dir) / TAGS_FILE
    if tags_path.exists():
        return json.loads(tags_path.read_text())
    return {}


def _save_tags(store_dir, tags):
    tags_path = Path(store_dir) / TAGS_FILE
    tags_path.write_text(json.dumps(tags, indent=2, ensure_ascii=False))


def _update_tags(store_dir, record_id, tags_list):
    tags = _load_tags(store_dir)
    for t in tags_list:
        t = t.strip().lower()
        if not t:
            continue
        if t not in tags:
            tags[t] = []
        if record_id not in tags[t]:
            tags[t].append(record_id)
    _save_tags(store_dir, tags)


def cmd_new(args):
    """Create a new incident record."""
    store_dir = args.dir or DEFAULT_DIR
    records_path = _ensure_dirs(store_dir)
    record_id = _next_id(records_path)

    title = args.title if args.title is not None else _prompt("Title: ", required=True)
    severity = args.severity if args.severity is not None else _prompt("Severity (low/medium/high/critical): ", default="medium")
    summary = args.summary if args.summary is not None else _prompt("What happened?: ", required=True)
    cause = args.cause if args.cause is not None else _prompt("Root cause: ", default="unknown")
    action = args.action if args.action is not None else _prompt("What was done?: ", default="")
    prevention = args.prevent if args.prevent is not None else _prompt("How to prevent recurrence?: ", default="")
    tags_raw = args.tags if args.tags is not None else _prompt("Tags (comma-separated): ", default="")
    tags = [t.strip() for t in tags_raw.split(",") if t.strip()] if tags_raw else []

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    content = f"""# Incident {record_id}: {title}

**Date:** {now}
**Severity:** {severity}
**Tags:** {', '.join(tags) if tags else 'none'}

## Summary

{summary}

## Root Cause

{cause}

## Action Taken

{action if action else 'Not documented.'}

## Prevention

{prevention if prevention else 'Not documented.'}

---
*Created by aftermath v0.1.0*
"""

    rp = _record_path(store_dir, record_id)
    rp.write_text(content)

    if tags:
        _update_tags(store_dir, record_id, tags)

    print(f"Record {record_id} saved to {rp}")
    return 0


def cmd_list(args):
    """List all incident records."""
    store_dir = args.dir or DEFAULT_DIR
    records_path = Path(store_dir) / RECORDS_DIR
    if not records_path.exists():
        print("No records found.")
        return 0

    records = sorted(records_path.glob("*.md"), key=lambda p: p.stem)
    if not records:
        print("No records found.")
        return 0

    tag_filter = [t.strip().lower() for t in args.tag.split(",")] if args.tag else None

    for rp in records:
        text = rp.read_text()
        title_line = text.split("\n")[0] if text else rp.stem
        severity = ""
        tags = ""
        for line in text.split("\n")[:10]:
            if line.startswith("**Severity:**"):
                severity = line.split(":", 1)[1].strip()
            if line.startswith("**Tags:**"):
                tags = line.split(":", 1)[1].strip()

        if tag_filter:
            record_tags = [t.strip().lower() for t in tags.split(",")]
            if not any(t in record_tags for t in tag_filter):
                continue

        print(f"  [{rp.stem}] {severity:10s} | {title_line.lstrip('# ')}")

    print(f"\n{len(list(records_path.glob('*.md')))} total records")
    return 0


def cmd_show(args):
    """Show a specific incident record."""
    store_dir = args.dir or DEFAULT_DIR
    rp = _record_path(store_dir, args.id)
    if not rp.exists():
        print(f"Record {args.id} not found.")
        return 1
    print(rp.read_text())
    return 0


def cmd_tags(args):
    """Show aggregated tag analysis."""
    store_dir = args.dir or DEFAULT_DIR
    tags = _load_tags(store_dir)
    if not tags:
        print("No tags found.")
        return 0

    sorted_tags = sorted(tags.items(), key=lambda x: len(x[1]), reverse=True)
    print("\nTag recurrence analysis:")
    print(f"{'Tag':20s} {'Count':6s}  Records")
    print("-" * 60)
    for tag, records in sorted_tags:
        count = len(records)
        record_str = ", ".join(records[:8])
        if len(records) > 8:
            record_str += "..."
        print(f"{tag:20s} {count:6d}  {record_str}")

    if len(sorted_tags) >= 2:
        top_tag = sorted_tags[0][0]
        top_count = len(sorted_tags[0][1])
        print(f"\nMost frequent tag: '{top_tag}' ({top_count} records)")
        if top_count >= 2:
            print("This pattern has recurred. Consider a structural fix.")

    return 0


def _prompt(msg, default=None, required=False):
    """Simple prompt for interactive mode."""
    if default:
        msg = f"{msg} [{default}] "
    val = input(msg).strip()
    if not val and default:
        return default
    if not val and required:
        return _prompt(msg, default, required)
    return val


def main():
    parser = argparse.ArgumentParser(
        description="aftermath - Lightweight incident retrospective CLI",
        epilog="""
Examples:
  aftermath new
  aftermath new --title "DB outage" --severity critical --summary "..."
  aftermath list
  aftermath list --tag database
  aftermath show 001
  aftermath tags
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--dir", default=None, help=f"Storage directory (default: {DEFAULT_DIR})")
    parser.add_argument("--json", action="store_true", help="JSON output (where supported)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_new = sub.add_parser("new", help="Create a new incident record")
    p_new.add_argument("--title", help="Incident title")
    p_new.add_argument("--severity", choices=["low", "medium", "high", "critical"], help="Severity level")
    p_new.add_argument("--summary", help="What happened")
    p_new.add_argument("--cause", help="Root cause")
    p_new.add_argument("--action", help="Action taken")
    p_new.add_argument("--prevent", help="Prevention plan")
    p_new.add_argument("--tags", help="Comma-separated tags")
    p_new.set_defaults(func=cmd_new)

    p_list = sub.add_parser("list", help="List incident records")
    p_list.add_argument("--tag", help="Filter by tag (comma-separated)")
    p_list.set_defaults(func=cmd_list)

    p_show = sub.add_parser("show", help="Show an incident record")
    p_show.add_argument("id", help="Record ID (e.g. 001)")
    p_show.set_defaults(func=cmd_show)

    p_tags = sub.add_parser("tags", help="Show tag recurrence analysis")
    p_tags.set_defaults(func=cmd_tags)

    args = parser.parse_args()
    if hasattr(args, "func"):
        return args.func(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
