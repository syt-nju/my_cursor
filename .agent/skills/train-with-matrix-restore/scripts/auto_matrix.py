import argparse
import fcntl
import logging
import os
import re
import signal
import subprocess
import time
from pathlib import Path

logger = logging.getLogger("auto_matrix")
SWIFT_ENTRY = re.compile(r"(?:^|/)swift/cli/(?:_megatron/)?(?:sft|pt|rlhf)\.py$")
SWIFT_MODULE = re.compile(r"swift\.cli\.(?:_megatron\.)?(?:sft|pt|rlhf)$")
VERL_ENTRIES = {
    "verl.trainer.main_ppo", "verl.trainer.main_ppo_v0",
    "verl.trainer.sft_trainer", "verl.trainer.sft_trainer_ray",
    "recipe.dapo.main_dapo", "swift.ray.megatron.pipeline",
}
RAY_TRAINER = re.compile(
    r"^ray::(?:ActorRolloutRefWorker|TrainingWorker|MegatronWorker|"
    r"TaskRunnerV1|TaskRunner|DAPOTaskRunner)(?:\.|\s|$)"
)


def training_reason(argv, env=None):
    if not argv:
        return None
    title = argv[0]
    if RAY_TRAINER.match(title):
        return "training Ray actor"
    if re.match(r"^ray::(?:WorkerDict(?:\.|\s|$)|FusedWorker_)", title):
        if env and env.get("WG_BACKEND") == "ray" and env.get("WG_PREFIX"):
            return "verl colocated worker"
    executable = Path(title).name
    if executable in {"swift", "megatron"}:
        return "swift training CLI" if len(argv) > 1 and argv[1] in {"sft", "pt", "rlhf"} else None
    if not (re.fullmatch(r"python(?:\d+(?:\.\d+)*)?", executable)
            or executable in {"torchrun", "accelerate", "deepspeed"}):
        return None
    if "-c" in argv[:3]:
        return None
    for index, arg in enumerate(argv[1:], 1):
        if SWIFT_ENTRY.search(arg) or SWIFT_MODULE.fullmatch(arg) or arg in VERL_ENTRIES:
            return "training entry point"
        if re.search(r"(?:^|/)verl/trainer/(?:main_ppo(?:_v0)?|sft_trainer(?:_ray)?)\.py$", arg):
            return "verl training script"
        if re.search(r"(?:^|/)recipe/dapo/main_dapo\.py$", arg):
            return "DAPO training script"
        if Path(arg).name in {"swift", "megatron"} and index + 1 < len(argv):
            if argv[index + 1] in {"sft", "pt", "rlhf"}:
                return "swift training CLI"
    return None


def process_kind(argv):
    title = argv[0]
    executable = Path(title).name
    if executable.startswith("python") and "-c" not in argv[:3]:
        if any(Path(arg).name in {"matrix_gpu_warmer.py", "gpu_warmer_multi.py"} for arg in argv[1:3]):
            return "warmer"
    return None


def inspect_processes(proc_root=Path("/proc")):
    training, warmers = [], []
    for proc in proc_root.iterdir():
        if not proc.name.isdigit() or int(proc.name) == os.getpid():
            continue
        try:
            argv = [arg.decode(errors="replace") for arg in (proc / "cmdline").read_bytes().split(b"\0") if arg]
            if not argv:
                continue
            env = None
            if argv[0].startswith(("ray::WorkerDict", "ray::FusedWorker_")):
                env = dict(item.decode(errors="replace").split("=", 1)
                           for item in (proc / "environ").read_bytes().split(b"\0")
                           if item.startswith((b"WG_BACKEND=", b"WG_PREFIX=")))
            reason = training_reason(argv, env)
            if reason:
                training.append(int(proc.name))
            kind = process_kind(argv)
            if kind == "warmer":
                warmers.append(int(proc.name))
        except (FileNotFoundError, ProcessLookupError) as exc:
            logger.error("Process disappeared during inspection: pid=%s (%s)", proc.name, type(exc).__name__)
        except OSError as exc:
            logger.error("Cannot inspect process pid=%s: %s", proc.name, exc)
            raise
    return training, warmers


def gpu_usage(gpus):
    result = subprocess.run(
        ["nvidia-smi", "-i", gpus, "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
        check=True, capture_output=True, text=True, timeout=3,
    )
    values = [float(line.strip()) for line in result.stdout.splitlines() if line.strip()]
    if not values or any(not 0 <= value <= 100 for value in values):
        raise ValueError("Invalid GPU utilization sample")
    return max(values)


def decision(training, external_warmers, usage, threshold):
    if training:
        return False, f"training detected: pids={training}"
    if external_warmers:
        return False, f"existing unmanaged warmer: pids={external_warmers}"
    if usage >= threshold:
        return False, f"GPU utilization {usage:g}% exceeds idle threshold"
    return True, "idle"


class Warmer:
    def __init__(self, args):
        self.args = args
        self.process = None

    def owned_pids(self):
        if self.process is None:
            return set()
        result = subprocess.run(["ps", "-eo", "pid=,pgid="], check=True,
                                capture_output=True, text=True, timeout=3)
        return {int(pid) for pid, group in (line.split() for line in result.stdout.splitlines())
                if int(group) == self.process.pid}

    def start(self):
        args = self.args
        env = dict(os.environ)
        env.pop("CUDA_VISIBLE_DEVICES", None)
        self.process = subprocess.Popen(
            [args.python, str(args.warmer_script), "--gpus", args.gpus,
             "--mem-gb", str(args.mem_gb), "--busy-ms", str(args.busy_ms),
             "--idle-ms", str(args.idle_ms), "--n", str(args.n)],
            env=env, start_new_session=True,
        )
        logger.info("Started warmer pid=%s", self.process.pid)

    def sample_usage(self):
        """Pause owned compute before sampling so warmer work is excluded."""
        if self.process is None or self.process.poll() is not None:
            return gpu_usage(self.args.gpus)
        group = self.process.pid
        os.killpg(group, signal.SIGSTOP)
        try:
            # Let in-flight kernels and the NVIDIA utilization sample drain.
            time.sleep(self.args.sample_seconds)
            return gpu_usage(self.args.gpus)
        finally:
            try:
                os.killpg(group, signal.SIGCONT)
            except ProcessLookupError as exc:
                logger.error("Warmer exited while sampling: %s", exc)

    def stop(self):
        if self.process is None:
            return
        group = self.process.pid
        try:
            os.killpg(group, signal.SIGTERM)
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                self.process.poll()
                if not self.owned_pids():
                    break
                time.sleep(0.1)
            if self.owned_pids():
                os.killpg(group, signal.SIGKILL)
            self.process.wait(timeout=3)
        except ProcessLookupError as exc:
            logger.error("Warmer process group already exited: %s", exc)
            self.process.wait(timeout=3)
        logger.info("Stopped owned warmer group=%s", group)
        self.process = None


def read_args():
    parser = argparse.ArgumentParser(description="Protect training and fill idle GPU time")
    parser.add_argument("--gpus", default=os.getenv("WARMER_GPUS", "0,1,2,3,4,5,6,7"))
    parser.add_argument("--python", default=os.getenv("WARMER_PYTHON", "python3"))
    parser.add_argument("--warmer-script", type=Path, default=Path(__file__).with_name("matrix_gpu_warmer.py"))
    parser.add_argument("--interval", type=float, default=float(os.getenv("CHECK_INTERVAL", "2")))
    parser.add_argument("--probe-interval", type=float, default=float(os.getenv("PROBE_INTERVAL", "3")))
    parser.add_argument("--sample-seconds", type=float, default=float(os.getenv("SAMPLE_SECONDS", "2")))
    parser.add_argument("--idle-seconds", type=float, default=float(os.getenv("IDLE_SECONDS", "300")))
    parser.add_argument("--idle-samples", type=int, default=int(os.getenv("IDLE_SAMPLES", "30")))
    parser.add_argument("--gpu-threshold", type=float, default=float(os.getenv("GPU_THRESHOLD", "1")))
    parser.add_argument("--mem-gb", type=float, default=float(os.getenv("WARMER_MEM_GB", "1")))
    parser.add_argument("--busy-ms", type=float, default=float(os.getenv("WARMER_BUSY_MS", "75")))
    parser.add_argument("--idle-ms", type=float, default=float(os.getenv("WARMER_IDLE_MS", "25")))
    parser.add_argument("--n", type=int, default=int(os.getenv("WARMER_N", "4096")))
    parser.add_argument("--check", action="store_true", help="Print one decision without starting/stopping processes")
    args = parser.parse_args()
    if not re.fullmatch(r"\d+(?:,\d+)*", args.gpus):
        parser.error("--gpus must contain physical GPU indices separated by commas")
    if not (0 < args.interval < float("inf") and args.sample_seconds >= 2
            and args.sample_seconds < args.probe_interval < float("inf")
            and 0 <= args.idle_seconds < float("inf") and args.idle_samples > 0
            and 0 <= args.gpu_threshold <= 100 and 0 < args.mem_gb < float("inf")
            and 0 < args.busy_ms < float("inf") and 0 <= args.idle_ms < float("inf") and args.n > 0):
        parser.error("Invalid polling, utilization, or warmer configuration")
    return args


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    args = read_args()
    warmer = Warmer(args)
    logger.info("Configuration: interval=%gs probe_interval=%gs sample_seconds=%gs "
                "idle_seconds=%gs idle_samples=%s gpu_threshold=%g%% gpus=%s",
                args.interval, args.probe_interval, args.sample_seconds,
                args.idle_seconds, args.idle_samples, args.gpu_threshold, args.gpus)
    stopping = False

    def request_stop(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    with open("/tmp/auto_matrix.lock", "a") as lock:
        if not args.check:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                logger.error("Another auto_matrix controller holds the lock: %s", exc)
                return 1
        idle_since = None
        idle_samples = 0
        previous = None
        sampled_at = 0
        usage = 0
        try:
            while not stopping:
                sampled = False
                try:
                    training, warmers = inspect_processes()
                    owned = warmer.owned_pids()
                    active = warmer.process is not None and warmer.process.poll() is None
                    if warmer.process is not None and not active:
                        warmer.stop()
                        idle_since = None
                        idle_samples = 0
                    external = [pid for pid in warmers if pid not in owned]
                    if not training and not external:
                        if not active or time.monotonic() - sampled_at >= args.probe_interval:
                            usage = warmer.sample_usage()
                            sampled_at = time.monotonic()
                            sampled = True
                    allowed, reason = decision(training, external, usage, args.gpu_threshold)
                except Exception as exc:
                    logger.error("Monitoring failed (%s); warmer disabled", type(exc).__name__)
                    allowed, reason = False, "monitoring unavailable"
                if reason != previous:
                    logger.info("%s", reason)
                    previous = reason
                if stopping:
                    break
                if args.check:
                    logger.info("Decision: %s", "eligible after idle delay" if allowed else "blocked")
                    return 0 if allowed else 1
                if not allowed:
                    idle_since = None
                    idle_samples = 0
                    warmer.stop()
                else:
                    now = time.monotonic()
                    if idle_since is None:
                        idle_since = now
                    if sampled and not active:
                        idle_samples += 1
                    if (warmer.process is None and now - idle_since >= args.idle_seconds
                            and idle_samples >= args.idle_samples):
                        warmer.start()
                        sampled_at = time.monotonic()
                deadline = time.monotonic() + args.interval
                while not stopping and time.monotonic() < deadline:
                    time.sleep(min(0.2, max(0, deadline - time.monotonic())))
        finally:
            warmer.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
