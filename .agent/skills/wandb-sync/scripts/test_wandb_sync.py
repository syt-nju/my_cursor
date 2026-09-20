#!/usr/bin/env python3

import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("wandb_sync.py")
SPEC = importlib.util.spec_from_file_location("wandb_sync", SCRIPT)
wandb_sync = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(wandb_sync)


class NewestRunsAllTest(unittest.TestCase):
    def test_returns_latest_runs_across_projects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            runs = [
                ("alpha", "offline-run-20260901_100000-a"),
                ("beta", "run-20260904_100000-b"),
                ("alpha", "offline-run-20260903_100000-c"),
                ("gamma", "offline-run-20260902_100000-d"),
            ]
            for project, name in runs:
                (base / project / "wandb" / name).mkdir(parents=True)

            newest = wandb_sync.newest_runs_all(base, 3)

            self.assertEqual(
                [(project, run.name) for project, run in newest],
                [
                    ("beta", "run-20260904_100000-b"),
                    ("alpha", "offline-run-20260903_100000-c"),
                    ("gamma", "offline-run-20260902_100000-d"),
                ],
            )


if __name__ == "__main__":
    unittest.main()
