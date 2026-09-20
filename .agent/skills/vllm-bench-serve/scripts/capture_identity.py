#!/usr/bin/env python3
"""Capture the exact vLLM benchmark implementation and Python environment."""

from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import logging
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Any

logger = logging.getLogger("capture-benchmark-identity")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Write vLLM Benchmark CLI and Python environment identity."
    )
    parser.add_argument("--output", required=True, type=pathlib.Path)
    return parser.parse_args()


def run_git(repository: pathlib.Path, *args: str) -> str | None:
    if shutil.which("git") is None:
        return None
    result = subprocess.run(
        ["git", "-C", str(repository), *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def find_repository(path: pathlib.Path) -> pathlib.Path | None:
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def get_install_source(distribution: importlib.metadata.Distribution) -> Any:
    direct_url = distribution.read_text("direct_url.json")
    return json.loads(direct_url) if direct_url else None


def detect_environment() -> tuple[str, str]:
    if virtual_env := os.environ.get("VIRTUAL_ENV"):
        return "venv", virtual_env
    if conda_prefix := os.environ.get("CONDA_PREFIX"):
        return "conda", conda_prefix
    return "system-or-other", sys.prefix


def collect_identity() -> dict[str, Any]:
    distribution = importlib.metadata.distribution("vllm")
    spec = importlib.util.find_spec("vllm")
    if spec is None or spec.origin is None:
        raise RuntimeError("cannot locate the installed vllm package")

    package_location = pathlib.Path(spec.origin).resolve().parent
    repository = find_repository(package_location)
    environment_type, environment_path = detect_environment()

    identity: dict[str, Any] = {
        "benchmark_suite": "vLLM Benchmark CLI",
        "benchmark_command": "vllm bench serve",
        "benchmark_implementation": "vllm.benchmarks.serve",
        "vllm_version": distribution.version,
        "vllm_executable": shutil.which("vllm"),
        "vllm_package_location": str(package_location),
        "install_source": get_install_source(distribution),
        "python_version": sys.version,
        "python_executable": sys.executable,
        "environment_type": environment_type,
        "environment_path": environment_path,
    }

    if repository is not None:
        status = run_git(repository, "status", "--porcelain")
        identity["repository_path"] = str(repository)
        identity["repository_commit"] = run_git(repository, "rev-parse", "HEAD")
        identity["repository_dirty"] = bool(status)

    return identity


def run(output_path: pathlib.Path) -> None:
    identity = collect_identity()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(identity, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(identity, ensure_ascii=False, indent=2))
    logger.info("Benchmark identity saved to %s", output_path)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        args = parse_args()
        run(args.output)
    except (
        OSError,
        RuntimeError,
        json.JSONDecodeError,
        importlib.metadata.PackageNotFoundError,
    ) as error:
        logger.error("Failed to capture benchmark identity: %s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
