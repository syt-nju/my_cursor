#!/usr/bin/env python3
"""Pure-stdlib statistics, Pareto frontier, and run-ledger summary engine."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path
from typing import Any

BASELINE_TAG = "research-baseline"
SPEC_RELPATH = ".research/spec.json"


def default_state_dir(repo: Path) -> Path:
    env = os.environ.get("RESEARCH_STATE_DIR")
    if env:
        return Path(env).expanduser().resolve()
    resolved = repo.resolve()
    return resolved.parent / f"{resolved.name}-research-state"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_spec_from_baseline(repo: Path, spec_path: Path | None = None) -> dict[str, Any]:
    if spec_path is not None:
        raw = spec_path.read_text(encoding="utf-8")
    else:
        proc = subprocess.run(
            ["git", "-C", str(repo), "show", f"{BASELINE_TAG}:{SPEC_RELPATH}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Failed to read {SPEC_RELPATH} from tag '{BASELINE_TAG}': {proc.stderr.strip()}"
            )
        raw = proc.stdout
    spec = json.loads(raw)
    validate_spec(spec)
    return spec


def validate_spec(spec: dict[str, Any]) -> None:
    mode = spec.get("mode")
    if mode not in ("objective", "pareto"):
        raise ValueError(f"spec.mode must be 'objective' or 'pareto', got {mode!r}")
    if not spec.get("eval_cmd") or not isinstance(spec["eval_cmd"], str):
        raise ValueError("spec.eval_cmd must be a non-empty string")
    metrics = spec.get("metrics")
    if not isinstance(metrics, dict) or not metrics:
        raise ValueError("spec.metrics must be a non-empty mapping")

    roles: list[str] = []
    for name, cfg in metrics.items():
        if cfg.get("direction") not in ("higher", "lower"):
            raise ValueError(f"metric {name!r}: direction must be 'higher' or 'lower'")
        if cfg.get("source") not in ("samples", "summary"):
            raise ValueError(f"metric {name!r}: source must be 'samples' or 'summary'")
        role = cfg.get("role")
        if role not in ("primary", "guardrail", "objective"):
            raise ValueError(f"metric {name!r}: role must be 'primary', 'guardrail', or 'objective'")
        roles.append(role)

    if mode == "objective":
        if roles.count("primary") != 1:
            raise ValueError("mode='objective' requires exactly 1 metric with role='primary'")
    else:
        obj_count = roles.count("objective")
        if not (2 <= obj_count <= 3):
            raise ValueError(f"mode='pareto' requires 2 to 3 metrics with role='objective', got {obj_count}")


def load_samples(path: Path) -> dict[str, dict[str, float]]:
    samples: dict[str, dict[str, float]] = {}
    with path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            sid = row.get("id")
            if sid is None or sid == "":
                raise ValueError(f"{path}:{lineno}: missing 'id'")
            sid_str = str(sid)
            if sid_str in samples:
                raise ValueError(f"{path}:{lineno}: duplicate sample id {sid_str!r}")
            metrics = row.get("metrics")
            if not isinstance(metrics, dict):
                raise ValueError(f"{path}:{lineno}: 'metrics' must be an object")
            samples[sid_str] = {k: float(v) for k, v in metrics.items()}
    if not samples:
        raise ValueError(f"{path}: no samples found")
    return samples


def _percentile(sorted_vals: list[float], q: float) -> float:
    n = len(sorted_vals)
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (pos - lo) * (sorted_vals[hi] - sorted_vals[lo])


def paired_bootstrap_ci(
    diffs: list[float],
    n_resamples: int = 2000,
    ci_level: float = 0.95,
    seed: int = 42,
) -> tuple[float, float, float]:
    n = len(diffs)
    if n == 0:
        raise ValueError("Cannot bootstrap empty diffs")
    point = sum(diffs) / n
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_resamples):
        total = 0.0
        for _ in range(n):
            total += diffs[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    alpha = (1.0 - ci_level) / 2.0
    return point, _percentile(means, alpha), _percentile(means, 1.0 - alpha)


def evaluate_run(
    spec: dict[str, Any],
    summary_data: dict[str, Any],
    cand_samples: dict[str, dict[str, float]] | None,
    ref_summary: dict[str, Any] | None,
    ref_samples: dict[str, dict[str, float]] | None,
    is_baseline: bool = False,
) -> tuple[bool, list[str], dict[str, bool], dict[str, dict[str, Any]]]:
    fail_reasons: list[str] = []
    gates_in = summary_data.get("gates", {})
    if not isinstance(gates_in, dict):
        raise ValueError("summary.json 'gates' must be an object")

    gates_out: dict[str, bool] = {}
    for gate_name in spec.get("hard_gates", []):
        passed = bool(gates_in.get(gate_name, False))
        gates_out[gate_name] = passed
        if not passed:
            fail_reasons.append(f"hard_gate failed: {gate_name}")

    bs_cfg = spec.get("bootstrap", {})
    n_resamples = int(bs_cfg.get("n_resamples", 2000))
    ci_level = float(bs_cfg.get("ci_level", 0.95))
    seed = int(bs_cfg.get("seed", 42))
    mode = spec["mode"]

    summary_metrics = summary_data.get("metrics", {})
    if not isinstance(summary_metrics, dict):
        raise ValueError("summary.json 'metrics' must be an object")
    ref_summary_metrics = (ref_summary or {}).get("metrics", {})

    aligned_ids: list[str] | None = None
    needs_samples = any(cfg["source"] == "samples" for cfg in spec["metrics"].values())
    if needs_samples:
        if cand_samples is None:
            raise ValueError("spec requires source='samples' metrics, but samples.jsonl is missing")
        if not is_baseline:
            if ref_samples is None:
                raise ValueError("reference samples.jsonl is missing for paired bootstrap")
            if set(cand_samples.keys()) != set(ref_samples.keys()):
                missing = len(set(ref_samples.keys()) - set(cand_samples.keys()))
                extra = len(set(cand_samples.keys()) - set(ref_samples.keys()))
                raise ValueError(
                    f"sample_id mismatch vs reference (missing={missing}, extra={extra})"
                )
            aligned_ids = sorted(cand_samples.keys())
        else:
            aligned_ids = sorted(cand_samples.keys())

    metrics_out: dict[str, dict[str, Any]] = {}
    for idx, (name, cfg) in enumerate(spec["metrics"].items()):
        sign = 1.0 if cfg["direction"] == "higher" else -1.0
        role = cfg["role"]
        source = cfg["source"]

        entry: dict[str, Any] = {
            "direction": cfg["direction"],
            "role": role,
            "source": source,
        }

        if source == "samples":
            assert cand_samples is not None and aligned_ids is not None
            try:
                cand_vals = [float(cand_samples[sid][name]) for sid in aligned_ids]
            except KeyError as exc:
                raise ValueError(f"samples.jsonl missing metric {name!r} for sample {exc}") from exc
            value = sum(cand_vals) / len(cand_vals)
            entry["value"] = round(value, 6)

            if is_baseline:
                entry.update({"ref": None, "gain": None, "gain_ci_low": None, "gain_ci_high": None})
                passed = _check_value_bounds(name, value, cfg, fail_reasons)
                entry["pass"] = passed
            else:
                assert ref_samples is not None
                ref_vals = [float(ref_samples[sid][name]) for sid in aligned_ids]
                ref_mean = sum(ref_vals) / len(ref_vals)
                diffs = [sign * (c - r) for c, r in zip(cand_vals, ref_vals)]
                gain, ci_lo, ci_hi = paired_bootstrap_ci(
                    diffs, n_resamples=n_resamples, ci_level=ci_level, seed=seed + idx
                )
                entry.update(
                    {
                        "ref": round(ref_mean, 6),
                        "gain": round(gain, 6),
                        "gain_ci_low": round(ci_lo, 6),
                        "gain_ci_high": round(ci_hi, 6),
                        "method": "paired_bootstrap",
                    }
                )
                passed = _check_value_bounds(name, value, cfg, fail_reasons)
                if mode == "objective" and role == "primary":
                    min_delta = float(cfg.get("min_delta", 0.0))
                    if not (ci_lo > min_delta):
                        passed = False
                        fail_reasons.append(
                            f"primary {name}: gain_ci_low={ci_lo:.6g} <= min_delta={min_delta:.6g}"
                        )
                elif role == "guardrail" and "max_regression" in cfg:
                    max_reg = float(cfg["max_regression"])
                    if not (ci_lo >= -max_reg):
                        passed = False
                        fail_reasons.append(
                            f"guardrail {name}: gain_ci_low={ci_lo:.6g} < -max_regression={-max_reg:.6g}"
                        )
                entry["pass"] = passed
        else:
            if name not in summary_metrics:
                raise ValueError(f"summary.json missing metric {name!r}")
            value = float(summary_metrics[name])
            entry["value"] = round(value, 6)
            ref_val = ref_summary_metrics.get(name) if not is_baseline else None
            if ref_val is not None:
                ref_val = float(ref_val)
                gain = sign * (value - ref_val)
                entry.update(
                    {
                        "ref": round(ref_val, 6),
                        "gain": round(gain, 6),
                        "gain_ci_low": None,
                        "gain_ci_high": None,
                        "method": "point_only",
                    }
                )
            else:
                gain = None
                entry.update({"ref": None, "gain": None, "gain_ci_low": None, "gain_ci_high": None})

            passed = _check_value_bounds(name, value, cfg, fail_reasons)
            if not is_baseline and gain is not None:
                if mode == "objective" and role == "primary":
                    min_delta = float(cfg.get("min_delta", 0.0))
                    if not (gain > min_delta):
                        passed = False
                        fail_reasons.append(
                            f"primary {name} (point_only): gain={gain:.6g} <= min_delta={min_delta:.6g}"
                        )
                elif role == "guardrail" and "max_regression" in cfg:
                    max_reg = float(cfg["max_regression"])
                    if not (gain >= -max_reg):
                        passed = False
                        fail_reasons.append(
                            f"guardrail {name} (point_only): gain={gain:.6g} < -max_regression={-max_reg:.6g}"
                        )
            entry["pass"] = passed

        metrics_out[name] = entry

    return len(fail_reasons) == 0, fail_reasons, gates_out, metrics_out


def _check_value_bounds(
    name: str, value: float, cfg: dict[str, Any], fail_reasons: list[str]
) -> bool:
    ok = True
    if "min_value" in cfg and value < float(cfg["min_value"]):
        ok = False
        fail_reasons.append(f"{name}: value={value:.6g} < min_value={cfg['min_value']}")
    if "max_value" in cfg and value > float(cfg["max_value"]):
        ok = False
        fail_reasons.append(f"{name}: value={value:.6g} > max_value={cfg['max_value']}")
    return ok


def load_runs(state_dir: Path) -> list[dict[str, Any]]:
    runs_dir = state_dir / "runs"
    if not runs_dir.exists():
        return []
    records: list[dict[str, Any]] = []
    for entry in sorted(runs_dir.iterdir()):
        meta_path = entry / "meta.json"
        if not entry.is_dir() or not meta_path.is_file():
            continue
        rec = json.loads(meta_path.read_text(encoding="utf-8"))
        review_path = entry / "review.json"
        if review_path.is_file():
            rec["review"] = json.loads(review_path.read_text(encoding="utf-8"))
            rec["review_status"] = rec["review"].get("review_status")
        else:
            rec["review"] = None
            rec["review_status"] = None
        records.append(rec)
    return records


def pareto_objectives(spec: dict[str, Any]) -> list[tuple[str, float]]:
    objs = [
        (k, 1.0 if v["direction"] == "higher" else -1.0)
        for k, v in spec["metrics"].items()
        if v["role"] == "objective"
    ]
    if not objs:
        objs = [
            (k, 1.0 if v["direction"] == "higher" else -1.0)
            for k, v in spec["metrics"].items()
            if v["role"] in ("primary", "guardrail")
        ]
    return objs


def compute_pareto(
    runs: list[dict[str, Any]],
    spec: dict[str, Any],
    split: str = "dev",
    include_baseline: bool = False,
) -> list[dict[str, Any]]:
    objs = pareto_objectives(spec)
    eligible: list[dict[str, Any]] = []
    for r in runs:
        if r.get("split") != split or r.get("mech_status") != "mech_pass":
            continue
        is_base = bool(r.get("is_baseline"))
        if is_base and not include_baseline:
            continue
        if not is_base and r.get("review_status") != "accepted":
            continue
        metrics = r.get("metrics") or {}
        if all(k in metrics and metrics[k].get("value") is not None for k, _ in objs):
            eligible.append(r)

    frontier: list[dict[str, Any]] = []
    for a in eligible:
        a_vec = [sign * float(a["metrics"][k]["value"]) for k, sign in objs]
        dominated = False
        for b in eligible:
            if b["exp_id"] == a["exp_id"]:
                continue
            b_vec = [sign * float(b["metrics"][k]["value"]) for k, sign in objs]
            if all(bv >= av for bv, av in zip(b_vec, a_vec)) and any(
                bv > av for bv, av in zip(b_vec, a_vec)
            ):
                dominated = True
                break
        if not dominated:
            frontier.append(a)
    return frontier


def format_metrics_compact(rec: dict[str, Any]) -> str:
    metrics = rec.get("metrics") or {}
    if not metrics:
        return "-"
    parts: list[str] = []
    for name, m in metrics.items():
        val = m.get("value")
        ci_lo = m.get("gain_ci_low")
        gain = m.get("gain")
        if ci_lo is not None:
            parts.append(f"{name}={val:g} (gain {gain:+g}, CI_lo {ci_lo:+g})")
        elif gain is not None:
            parts.append(f"{name}={val:g} (gain {gain:+g})")
        else:
            parts.append(f"{name}={val:g}")
    return "; ".join(parts)


def render_summary_markdown(runs: list[dict[str, Any]], spec: dict[str, Any]) -> str:
    dev_pareto_ids = {r["exp_id"] for r in compute_pareto(runs, spec, split="dev")}
    lines = [
        "# Research Experiments Summary",
        "",
        f"- Mode: `{spec['mode']}`",
        f"- Total runs: {len(runs)} | Dev Pareto frontier: {len(dev_pareto_ids)}",
        "",
        "| exp_id | split | parent | ref | mech | review | pareto | metrics | hypothesis |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in runs:
        exp_id = r["exp_id"]
        split = r.get("split", "-")
        parent = r.get("parent_exp_id") or "-"
        ref = r.get("ref_exp_id") or "-"
        mech = r.get("mech_status", "-")
        review = "baseline" if r.get("is_baseline") else (r.get("review_status") or "pending")
        pareto = "YES" if exp_id in dev_pareto_ids else ""
        metrics_str = format_metrics_compact(r)
        hyp = (r.get("hypothesis") or "").replace("|", "\\|").replace("\n", " ").strip()
        if len(hyp) > 80:
            hyp = hyp[:77] + "..."
        lines.append(
            f"| `{exp_id}` | {split} | `{parent}` | `{ref}` | {mech} | {review} | {pareto} | {metrics_str} | {hyp} |"
        )
    return "\n".join(lines) + "\n"


def write_summary(state_dir: Path, spec: dict[str, Any]) -> Path:
    runs = load_runs(state_dir)
    md = render_summary_markdown(runs, spec)
    state_dir.mkdir(parents=True, exist_ok=True)
    target = state_dir / "summary.md"
    tmp = state_dir / f".summary.{os.getpid()}.tmp"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, target)
    return target


def _cmd_pareto(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    state_dir = Path(args.state_dir).resolve() if args.state_dir else default_state_dir(repo)
    spec = load_spec_from_baseline(repo, Path(args.spec) if args.spec else None)
    runs = load_runs(state_dir)
    frontier = compute_pareto(
        runs, spec, split=args.split, include_baseline=args.include_baseline
    )
    if args.json:
        print(json.dumps(frontier, indent=2, ensure_ascii=False))
        return 0
    if not frontier:
        print(f"No accepted {args.split} runs on Pareto frontier yet.")
        return 0
    print(f"Pareto frontier ({args.split}, {len(frontier)} runs):")
    for r in frontier:
        print(f"- {r['exp_id']} (parent={r.get('parent_exp_id') or '-'}): {format_metrics_compact(r)}")
        if r.get("hypothesis"):
            print(f"  hypothesis: {r['hypothesis']}")
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    state_dir = Path(args.state_dir).resolve() if args.state_dir else default_state_dir(repo)
    spec = load_spec_from_baseline(repo, Path(args.spec) if args.spec else None)

    cand_dir = state_dir / "runs" / args.cand
    ref_dir = state_dir / "runs" / args.ref
    for label, d in (("cand", cand_dir), ("ref", ref_dir)):
        if not (d / "summary.json").is_file():
            raise FileNotFoundError(f"{label} run '{d.name}' missing summary.json at {d}")

    cand_summary = json.loads((cand_dir / "summary.json").read_text(encoding="utf-8"))
    ref_summary = json.loads((ref_dir / "summary.json").read_text(encoding="utf-8"))
    cand_samples = load_samples(cand_dir / "samples.jsonl") if (cand_dir / "samples.jsonl").is_file() else None
    ref_samples = load_samples(ref_dir / "samples.jsonl") if (ref_dir / "samples.jsonl").is_file() else None

    passed, reasons, gates, metrics = evaluate_run(
        spec, cand_summary, cand_samples, ref_summary, ref_samples, is_baseline=False
    )
    payload = {
        "cand": args.cand,
        "ref": args.ref,
        "pass": passed,
        "fail_reasons": reasons,
        "gates": gates,
        "metrics": metrics,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"Compare {args.cand} vs {args.ref}: {'PASS' if passed else 'FAIL'}")
        for k, m in metrics.items():
            ci = (
                f" [{m['gain_ci_low']:+g}, {m['gain_ci_high']:+g}]"
                if m.get("gain_ci_low") is not None
                else ""
            )
            gain_s = f" gain={m['gain']:+g}" if m.get("gain") is not None else ""
            print(f"- {k} ({m['role']}, {m['direction']}): {m['value']:g} vs {m.get('ref')}{gain_s}{ci} -> {'OK' if m['pass'] else 'FAIL'}")
        if reasons:
            print("Reasons: " + "; ".join(reasons))
    return 0 if passed else 1


def _cmd_summary(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    state_dir = Path(args.state_dir).resolve() if args.state_dir else default_state_dir(repo)
    spec = load_spec_from_baseline(repo, Path(args.spec) if args.spec else None)
    runs = load_runs(state_dir)
    md = render_summary_markdown(runs, spec)
    if args.write:
        write_summary(state_dir, spec)
    print(md, end="")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Auto-research statistics and summary CLI.")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_par = sub.add_parser("pareto", help="Compute Pareto frontier over accepted runs.")
    p_par.add_argument("--repo", default=".")
    p_par.add_argument("--state-dir")
    p_par.add_argument("--spec")
    p_par.add_argument("--split", default="dev", choices=("dev", "holdout"))
    p_par.add_argument("--include-baseline", action="store_true")
    p_par.add_argument("--json", action="store_true")
    p_par.set_defaults(func=_cmd_pareto)

    p_cmp = sub.add_parser("compare", help="Offline paired comparison between two runs.")
    p_cmp.add_argument("--repo", default=".")
    p_cmp.add_argument("--state-dir")
    p_cmp.add_argument("--spec")
    p_cmp.add_argument("--cand", required=True)
    p_cmp.add_argument("--ref", required=True)
    p_cmp.add_argument("--json", action="store_true")
    p_cmp.set_defaults(func=_cmd_compare)

    p_sum = sub.add_parser("summary", help="Render compact Markdown summary of all runs.")
    p_sum.add_argument("--repo", default=".")
    p_sum.add_argument("--state-dir")
    p_sum.add_argument("--spec")
    p_sum.add_argument("--write", action="store_true", help="Also refresh <state_dir>/summary.md")
    p_sum.set_defaults(func=_cmd_summary)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
