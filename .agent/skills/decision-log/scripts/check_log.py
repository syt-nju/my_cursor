"""Check a decision log: numbering, supersession back-pointers, and open tickets it cites."""

import argparse
import re
import sys
from pathlib import Path

HEADING_RE = re.compile(r"^### D(\d+)\b")
TICKET_FILE_RE = re.compile(r"^T(\d{3})_")
TICKET_REF_RE = re.compile(r"\bT(\d{3})\b")
STATUS_RE = re.compile(r"^- 状态：(.*)$", re.M)
CLOSED_STATUSES = ("已关闭", "已取消")


def parse_entries(text: str) -> list[dict]:
    entries, current = [], None
    for line in text.splitlines():
        match = HEADING_RE.match(line)
        if match:
            current = {"id": int(match.group(1)), "heading": line, "body": []}
            entries.append(current)
        elif line.startswith(("## ", "### ")):
            current = None
        elif current is not None:
            current["body"].append(line)
    return entries


def superseded_ids(entry: dict) -> set[int]:
    ids = set()
    for line in entry["body"]:
        if line.lstrip().startswith("- 取代"):
            ids.update(int(n) for n in re.findall(r"\bD(\d+)\b", line))
    return ids - {entry["id"]}


def ticket_statuses(tasks_dir: Path) -> dict[int, str]:
    statuses = {}
    for path in sorted(tasks_dir.glob("T*.md")):
        match = TICKET_FILE_RE.match(path.name)
        status = STATUS_RE.search(path.read_text(encoding="utf-8"))
        if match and status:
            statuses[int(match.group(1))] = status.group(1).strip()
    return statuses


def check(entries: list[dict], statuses: dict[int, str] | None) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    by_id = {}
    for prev, entry in zip([None] + entries, entries):
        if entry["id"] in by_id:
            errors.append(f"D{entry['id']} 编号重复")
        elif prev and entry["id"] < prev["id"]:
            errors.append(f"D{entry['id']} 排在 D{prev['id']} 之后，编号乱序")
        by_id[entry["id"]] = entry

    for entry in entries:
        new = entry["id"]
        for old in sorted(superseded_ids(entry)):
            if old not in by_id:
                errors.append(f"D{new} 取代了不存在的 D{old}")
            elif not re.search(rf"被[^）)]*\bD{new}\b[^）)]*取代", by_id[old]["heading"]):
                warnings.append(f"D{old} 标题缺少回指：（部分被 D{new} 取代）")

    if statuses is not None:
        for entry in entries:
            text = "\n".join([entry["heading"], *entry["body"]])
            for num in sorted({int(n) for n in TICKET_REF_RE.findall(text)}):
                status = statuses.get(num)
                if status and not status.startswith(CLOSED_STATUSES):
                    warnings.append(f"D{entry['id']} 引用的 T{num:03d} 仍是「{status}」")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="decisions.md")
    parser.add_argument("--tasks", type=Path, help="handoff/tasks directory")
    args = parser.parse_args()

    entries = parse_entries(args.log.read_text(encoding="utf-8"))
    statuses = ticket_statuses(args.tasks) if args.tasks else None
    errors, warnings = check(entries, statuses)
    for message in errors:
        print(f"ERROR {message}")
    for message in warnings:
        print(f"WARN  {message}")
    print(f"{len(entries)} entries, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
