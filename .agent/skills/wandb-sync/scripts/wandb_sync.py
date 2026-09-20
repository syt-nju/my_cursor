#!/usr/bin/env python3
"""Continuously sync the newest W&B offline runs for multiple projects."""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import fcntl
import os
import re
import subprocess
import sys
import time
from pathlib import Path


DEFAULT_BASE = Path("/apdcephfs_tj5/share_303697531/yutengshen/wandb")
DEFAULT_PROJECTS = ("opd", "distill")
RUN_TIMESTAMP = re.compile(r"^(?:offline-)?run-(\d{8}_\d{6})-")


def log(message: str) -> None:
    stamp = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    print(f"[{stamp}] {message}", flush=True)


def newest_runs(base: Path, project: str, limit: int) -> list[Path]:
    wandb_dir = base / project / "wandb"
    candidates = [
        path
        for pattern in ("offline-run-*", "run-*")
        for path in wandb_dir.glob(pattern)
        if path.is_dir()
    ]
    return sorted(set(candidates), key=run_sort_key, reverse=True)[:limit]


def run_sort_key(path: Path) -> tuple[str, float, str]:
    match = RUN_TIMESTAMP.match(path.name)
    return (match.group(1) if match else "", path.stat().st_mtime, path.name)


def newest_runs_all(base: Path, limit: int) -> list[tuple[str, Path]]:
    candidates = [
        (project_dir.name, run_dir)
        for project_dir in base.iterdir()
        if project_dir.is_dir()
        for pattern in ("offline-run-*", "run-*")
        for run_dir in (project_dir / "wandb").glob(pattern)
        if run_dir.is_dir()
    ]
    return sorted(
        set(candidates), key=lambda item: run_sort_key(item[1]), reverse=True
    )[:limit]


def sync_run(project: str, run_dir: Path, entity: str | None) -> tuple[str, int]:
    cmd = [
        "wandb",
        "sync",
        "--include-synced",
        "--no-mark-synced",
        "--project",
        project,
    ]
    if entity:
        cmd.extend(["--entity", entity])
    cmd.append(str(run_dir))

    label = f"{project}/{run_dir.name}"
    log(f"START {label}")
    completed = subprocess.run(
        cmd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    output = completed.stdout.strip()
    if output:
        for line in output.splitlines():
            log(f"{label} | {line}")
    log(f"END   {label} rc={completed.returncode}")
    return label, completed.returncode


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Use worker threads to keep the latest W&B offline runs synced."
    )
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--projects", nargs="+", default=list(DEFAULT_PROJECTS))
    parser.add_argument(
        "--all-projects",
        action="store_true",
        help="discover projects below --base and track the latest runs globally",
    )
    parser.add_argument("--latest", type=int, default=3)
    parser.add_argument("--interval", type=int, default=60)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--once", action="store_true")
    # 默认锁名按项目派生，否则追踪不同项目组的实例会互相挡锁
    parser.add_argument("--lock-file", type=Path, default=None)
    args = parser.parse_args()
    if args.lock_file is None:
        slug = "all" if args.all_projects else "-".join(sorted(args.projects))
        args.lock_file = Path(f"/tmp/wandb_sync_{slug}.lock")
    return args


def main() -> int:
    args = parse_args()
    if args.latest < 1 or args.interval < 1 or args.workers < 1:
        raise SystemExit("--latest, --interval and --workers must be positive")
    if not os.environ.get("WANDB_API_KEY"):
        raise SystemExit("WANDB_API_KEY is not set")

    args.lock_file.parent.mkdir(parents=True, exist_ok=True)
    # 不能用 "w" 打开：那会在拿到 flock 之前就截断文件，
    # 抹掉当前持有者写入的 pid，让外部脚本读不到它。
    fd = os.open(args.lock_file, os.O_RDWR | os.O_CREAT, 0o644)
    lock_handle = os.fdopen(fd, "r+")
    try:
        fcntl.flock(lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit(f"another tracker already holds {args.lock_file}")
    lock_handle.seek(0)
    lock_handle.truncate()
    lock_handle.write(str(os.getpid()))
    lock_handle.flush()

    entity = os.environ.get("WANDB_ENTITY")
    log(
        f"tracker pid={os.getpid()} base={args.base} "
        f"projects={'(all)' if args.all_projects else args.projects} "
        f"latest={args.latest} interval={args.interval}s workers={args.workers} "
        f"entity={entity or '(wandb default)'}"
    )

    while True:
        jobs: list[tuple[str, Path]] = []
        if args.all_projects:
            jobs = newest_runs_all(args.base, args.latest)
            log(
                f"all projects: found {len(jobs)}/{args.latest} run(s): "
                + (
                    ", ".join(f"{project}/{run.name}" for project, run in jobs)
                    if jobs
                    else "(none)"
                )
            )
        else:
            for project in args.projects:
                runs = newest_runs(args.base, project, args.latest)
                log(
                    f"{project}: found {len(runs)}/{args.latest} run(s): "
                    + (", ".join(run.name for run in runs) if runs else "(none)")
                )
                jobs.extend((project, run) for run in runs)

        if jobs:
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=min(args.workers, len(jobs)),
                thread_name_prefix="wandb-sync",
            ) as executor:
                futures = [
                    executor.submit(sync_run, project, run_dir, entity)
                    for project, run_dir in jobs
                ]
                for future in concurrent.futures.as_completed(futures):
                    try:
                        future.result()
                    except Exception as exc:
                        log(f"worker exception: {exc!r}")

        if args.once:
            return 0
        log(f"sleeping {args.interval}s before rescanning")
        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        log("stopped by keyboard interrupt")
        raise SystemExit(130)
