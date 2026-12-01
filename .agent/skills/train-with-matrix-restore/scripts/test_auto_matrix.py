import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_matrix as monitor


class RecognitionTests(unittest.TestCase):
    def test_training_launchers_and_ray_workers(self):
        cases = [
            ["python", "/repo/swift/cli/sft.py", "--deepspeed", "zero2"],
            ["python3.12", "-m", "swift.cli._megatron.rlhf"],
            ["accelerate", "launch", "--config_file", "x.yaml", "swift/cli/sft.py"],
            ["deepspeed", "--hostfile", "hosts", "swift/cli/pt.py"],
            ["python", "/swift/bin/swift", "sft"],
            ["python", "-m", "torch.distributed.run", "-m", "verl.trainer.sft_trainer"],
            ["python", "-m", "recipe.dapo.main_dapo"],
            ["python", "/repo/recipe/dapo/main_dapo.py"],
            ["ray::ActorRolloutRefWorker.update_actor"],
            ["ray::TrainingWorker"],
            ["ray::TaskRunnerV1.run"],
            ["ray::MegatronWorker.train_step"],
        ]
        for argv in cases:
            with self.subTest(argv=argv):
                self.assertIsNotNone(monitor.training_reason(argv))

    def test_inference_and_inspection_do_not_count_as_training(self):
        cases = [
            ["python", "-m", "torch.distributed.run", "swift/cli/infer.py"],
            ["swift", "deploy", "--model", "sft"],
            ["vllm", "serve", "/models/megatron-sft"],
            ["python", "-c", 'print("swift/cli/sft.py")'],
            ["bash", "-c", "python -m verl.trainer.main_ppo"],
            ["rg", "TrainingWorker", "/repo/verl"],
            ["python", "-m", "verl.trainer.main_generation_server"],
            ["ray::vLLMHttpServer.generate"],
            ["ray::IDLE"],
        ]
        for argv in cases:
            with self.subTest(argv=argv):
                self.assertIsNone(monitor.training_reason(argv))

    def test_colocated_worker_requires_verl_environment(self):
        for title in ["ray::WorkerDict.actor_rollout_generate_sequences", "ray::FusedWorker_actor_critic.run"]:
            self.assertIsNone(monitor.training_reason([title], {}))
            self.assertIsNotNone(monitor.training_reason([title], {"WG_BACKEND": "ray", "WG_PREFIX": "global_pool"}))
        self.assertIsNone(monitor.training_reason(["ray::WorkerDictionary"], {"WG_BACKEND": "ray", "WG_PREFIX": "x"}))
        self.assertIsNone(monitor.process_kind(["bash", "-c", "matrix_gpu_warmer.py"]))

    def test_proc_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshots = {
                "101": (b"python\0-m\0verl.trainer.main_ppo\0", b""),
                "102": (b"ray::WorkerDict.run\0", b"WG_BACKEND=ray\0WG_PREFIX=global_pool\0"),
                "103": (b"vllm\0serve\0model\0", b""),
                "104": (b"python\0/repo/gpu_warmer_multi.py\0", b""),
            }
            for pid, (cmdline, environ) in snapshots.items():
                (root / pid).mkdir()
                (root / pid / "cmdline").write_bytes(cmdline)
                (root / pid / "environ").write_bytes(environ)
            training, warmers = monitor.inspect_processes(root)
            self.assertEqual(set(training), {101, 102})
            self.assertEqual(warmers, [104])


class UtilizationTests(unittest.TestCase):
    def test_busy_gpu_blocks_whole_group(self):
        with patch.object(monitor.subprocess, "run", return_value=SimpleNamespace(stdout="0\n0\n37\n0\n")):
            self.assertEqual(monitor.gpu_usage("0,1,2,3"), 37)
        self.assertFalse(monitor.decision([], [], 37, 1)[0])
        self.assertTrue(monitor.decision([], [], 0, 1)[0])
        self.assertFalse(monitor.decision([1], [], 0, 1)[0])
        self.assertFalse(monitor.decision([], [2], 0, 1)[0])

    def test_sample_pauses_only_owned_group_and_resumes_on_error(self):
        warmer = monitor.Warmer(SimpleNamespace(gpus="0,1", sample_seconds=2))
        warmer.process = SimpleNamespace(pid=123, poll=lambda: None)
        for fails in [False, True]:
            events = []
            def sample(gpus):
                events.append("sample")
                if fails:
                    raise OSError("sample failed")
                return 0
            with patch.object(monitor.os, "killpg", side_effect=lambda group, sig: events.append((group, sig))), \
                    patch.object(monitor.time, "sleep", side_effect=lambda delay: events.append(("sleep", delay))), \
                    patch.object(monitor, "gpu_usage", side_effect=sample):
                if fails:
                    with self.assertRaises(OSError):
                        warmer.sample_usage()
                else:
                    self.assertEqual(warmer.sample_usage(), 0)
            self.assertEqual(events, [(123, signal.SIGSTOP), ("sleep", 2), "sample", (123, signal.SIGCONT)])


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        lock = patch.object(monitor.fcntl, "flock")
        lock.start()
        self.addCleanup(lock.stop)
        for sig in [signal.SIGTERM, signal.SIGINT]:
            self.addCleanup(signal.signal, sig, signal.getsignal(sig))

    def test_idle_delay_prevents_immediate_start(self):
        args = SimpleNamespace(check=False, interval=0.001, idle_seconds=60, probe_interval=10, sample_seconds=2, idle_samples=30, gpus="0", gpu_threshold=1)
        count = 0

        def inspect():
            nonlocal count
            count += 1
            if count == 2:
                os.kill(os.getpid(), signal.SIGTERM)
            return [], []

        with patch.object(monitor, "read_args", return_value=args), \
                patch.object(monitor.Warmer, "start") as start, \
                patch.object(monitor, "inspect_processes", side_effect=inspect), \
                patch.object(monitor, "gpu_usage", return_value=0):
            self.assertEqual(monitor.main(), 0)
            start.assert_not_called()

    def test_restart_requires_idle_time_and_fresh_consecutive_samples(self):
        args = SimpleNamespace(check=False, interval=0.001, idle_seconds=300,
                               idle_samples=3, probe_interval=3, sample_seconds=2,
                               gpus="0", gpu_threshold=1)
        # Enough samples without enough time must not start. Busy, training,
        # and failed inspections each discard the preceding idle history.
        scenarios = [
            [(0, "idle"), (10, "idle"), (20, "idle"), (299, "idle"), (300, "idle")],
            [(0, "idle"), (300, "idle"), (301, "busy"), (302, "idle"),
             (602, "idle"), (603, "idle")],
            [(0, "idle"), (300, "idle"), (301, "training"), (302, "idle"),
             (602, "idle"), (603, "idle")],
            [(0, "idle"), (300, "idle"), (301, "failure"), (302, "idle"),
             (602, "idle"), (603, "idle")],
        ]
        for sequence in scenarios:
            clock = [0]
            index = [-1]
            starts = []

            class FakeWarmer:
                def __init__(self, args):
                    self.process = None

                def owned_pids(self):
                    return set()

                def sample_usage(self):
                    return 30 if sequence[index[0]][1] == "busy" else 0

                def start(self):
                    starts.append(index[0])
                    self.process = SimpleNamespace(poll=lambda: None)

                def stop(self):
                    self.process = None

            def inspect():
                index[0] += 1
                if index[0] == len(sequence):
                    os.kill(os.getpid(), signal.SIGTERM)
                    return [], []
                clock[0], mode = sequence[index[0]]
                if mode == "failure":
                    raise OSError("inspection unavailable")
                return ([123] if mode == "training" else [], [])

            def sleep(delay):
                clock[0] += delay + 0.001

            with self.subTest(sequence=sequence), \
                    patch.object(monitor, "read_args", return_value=args), \
                    patch.object(monitor, "Warmer", FakeWarmer), \
                    patch.object(monitor, "inspect_processes", side_effect=inspect), \
                    patch.object(monitor.time, "monotonic", side_effect=lambda: clock[0]), \
                    patch.object(monitor.time, "sleep", side_effect=sleep):
                self.assertEqual(monitor.main(), 0)
                self.assertEqual(starts, [len(sequence) - 1])

    def test_owned_parent_and_child_are_stopped(self):
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "fake_warmer.py"
            ready = Path(directory) / "ready"
            script.write_text(
                "import subprocess, sys, time\n"
                "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])\n"
                f"open({str(ready)!r}, 'w').write(str(child.pid))\n"
                "try:\n    child.wait()\nfinally:\n    child.terminate()\n"
            )
            args = SimpleNamespace(python=sys.executable, warmer_script=script, gpus="0",
                                   mem_gb=1, busy_ms=75, idle_ms=25, n=16)
            warmer = monitor.Warmer(args)
            unrelated = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
            try:
                warmer.start()
                deadline = time.monotonic() + 3
                while not ready.exists() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(ready.exists())
                child = int(ready.read_text())
                self.assertIn(child, warmer.owned_pids())
                warmer.stop()
                self.assertIsNone(warmer.process)
                if Path(f"/proc/{child}/stat").exists():
                    self.assertEqual(Path(f"/proc/{child}/stat").read_text().split()[2], "Z")
                self.assertIsNone(unrelated.poll())
            finally:
                warmer.stop()
                unrelated.terminate()
                unrelated.wait()

    def test_loop_stops_on_busy_gpu_training_and_monitoring_failure(self):
        args = SimpleNamespace(check=False, interval=0.001, idle_seconds=0,
                               probe_interval=0, sample_seconds=2, idle_samples=1, gpus="0", gpu_threshold=1)
        events = []
        count = 0
        mode = ""

        class FakeWarmer:
            def __init__(self, args):
                self.process = None

            def owned_pids(self):
                return set()

            def sample_usage(self):
                if mode == "failure" and count >= 2:
                    raise OSError("NVIDIA unavailable")
                return 30 if mode == "busy" and count >= 2 else 0

            def start(self):
                events.append("start")
                self.process = SimpleNamespace(poll=lambda: None)

            def stop(self):
                if self.process:
                    events.append("stop")
                self.process = None

        for mode in ["busy", "training", "failure"]:
            events.clear()
            count = 0

            def inspect():
                nonlocal count
                count += 1
                if count == 3:
                    os.kill(os.getpid(), signal.SIGTERM)
                return ([123] if mode == "training" and count >= 2 else [], [])

            with self.subTest(mode=mode), patch.object(monitor, "read_args", return_value=args), \
                    patch.object(monitor, "Warmer", FakeWarmer), \
                    patch.object(monitor, "inspect_processes", side_effect=inspect):
                self.assertEqual(monitor.main(), 0)
                self.assertEqual(events, ["start", "stop"])


if __name__ == "__main__":
    unittest.main()
