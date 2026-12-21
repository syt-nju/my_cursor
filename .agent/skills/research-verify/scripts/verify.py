#!/usr/bin/env python3
"""Mechanical verification gate and lock-free per-run recorder (stdlib-only)."""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import stats  # noqa: E402

BASELINE_TAG = stats.BASELINE_TAG
SPEC_RELPATH = stats.SPEC_RELPATH


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc


def _resolve_commit(repo: Path, rev: str) -> str:
    return _git(repo, "rev-parse", f"{rev}^{{commit}}").stdout.strip()


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _match_protected(rel_path: str, patterns: list[str]) -> bool:
    norm = rel_path.strip().lstrip("./")
    effective = list(patterns)
    if SPEC_RELPATH not in effective:
        effective.append(SPEC_RELPATH)
    for raw_pat in effective:
        pat = raw_pat.strip().lstrip("./")
        if not pat:
            continue
        if pat.endswith("/**"):
            prefix = pat[:-3].rstrip("/")
            if norm == prefix or norm.startswith(prefix + "/"):
                return True
        elif pat.endswith("/"):
            prefix = pat.rstrip("/")
            if norm == prefix or norm.startswith(prefix + "/"):
                return True
        if fnmatch.fnmatch(norm, pat):
            return True
    return False


def find_protected_violations(
    repo: Path,
    baseline_sha: str,
    commit_sha: str | None,
    protected_paths: list[str],
    staged: bool = False,
) -> list[str]:
    if staged:
        proc = _git(repo, "diff", "--cached", "--name-status", "-M")
    else:
        assert commit_sha is not None
        proc = _git(repo, "diff", "--name-status", "-M", baseline_sha, commit_sha)

    touched: list[str] = []
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        # Regular change: STATUS\tPATH; rename/copy: R100\tOLD\tNEW
        for p in parts[1:]:
            if p not in touched:
                touched.append(p)
    return [p for p in touched if _match_protected(p, protected_paths)]


def _check_baseline_tag_drift(repo: Path, state_dir: Path, baseline_sha: str) -> None:
    base_meta_path = state_dir / "runs" / "baseline_dev" / "meta.json"
    if not base_meta_path.is_file():
        return
    base_meta = json.loads(base_meta_path.read_text(encoding="utf-8"))
    if base_meta.get("commit") != baseline_sha:
        raise RuntimeError(
            f"Tag '{BASELINE_TAG}' drifted: pinned baseline_dev commit is "
            f"{base_meta.get('commit')}, but tag now points to {baseline_sha}"
        )


def _allocate_run_dir(state_dir: Path, commit_sha: str) -> tuple[str, Path]:
    runs_dir = state_dir / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
    base_id = f"{ts}_{commit_sha[:7]}"
    for suffix in range(0, 1000):
        exp_id = base_id if suffix == 0 else f"{base_id}_{suffix}"
        run_dir = runs_dir / exp_id
        try:
            run_dir.mkdir(parents=False, exist_ok=False)
            return exp_id, run_dir
        except FileExistsError:
            continue
    raise RuntimeError(f"Could not allocate unique run dir for {base_id}")


def _write_json_atomic(path: Path, data: Any) -> None:
    tmp = path.parent / f".{path.name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _sanitize_holdout_summary(raw: Any, spec: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("summary.json must be a JSON object")
    gates_raw = raw.get("gates", {})
    metrics_raw = raw.get("metrics", {})
    if not isinstance(gates_raw, dict):
        raise ValueError("summary.json 'gates' must be an object")
    if not isinstance(metrics_raw, dict):
        raise ValueError("summary.json 'metrics' must be an object")
    gates: dict[str, bool] = {}
    for name in spec.get("hard_gates", []):
        if name in gates_raw:
            val = gates_raw[name]
            if not isinstance(val, bool):
                raise ValueError(f"summary.json gate {name!r} must be boolean")
            gates[name] = val
    metrics: dict[str, float] = {}
    for name, cfg in spec["metrics"].items():
        if name not in metrics_raw:
            continue
        val = metrics_raw[name]
        if cfg.get("source") != "summary" and val is None:
            continue
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"summary.json metric {name!r} must be numeric")
        metrics[name] = float(val)
    return {"gates": gates, "metrics": metrics}


def _run_eval_in_clean_worktree(
    repo: Path,
    commit_sha: str,
    spec: dict[str, Any],
    split: str,
    holdout_dir: Path | None,
    run_dir: Path,
    private_dir: Path | None = None,
) -> tuple[bool, str | None, dict[str, Any] | None, dict[str, dict[str, float]] | None, str | None]:
    is_holdout = split == "holdout"
    if is_holdout:
        assert private_dir is not None
        private_dir.mkdir(parents=True, exist_ok=True)
        artifact_dir = private_dir
    else:
        artifact_dir = run_dir

    wt_root = Path(tempfile.mkdtemp(prefix="research-wt-"))
    out_dir = Path(tempfile.mkdtemp(prefix="research-eval-out-"))
    wt_dir = wt_root / "worktree"
    try:
        _git(repo, "worktree", "add", "--detach", str(wt_dir), commit_sha)
        # Preserve project .venv symlink (gitignored local venv per init-repo convention).
        repo_venv = repo / ".venv"
        wt_venv = wt_dir / ".venv"
        if (repo_venv.exists() or repo_venv.is_symlink()) and not wt_venv.exists():
            os.symlink(os.path.realpath(repo_venv), wt_venv)

        env = os.environ.copy()
        env["RESEARCH_SPLIT"] = split
        env["RESEARCH_DATA_DIR"] = str(holdout_dir) if holdout_dir else ""
        env["RESEARCH_EVAL_OUT"] = str(out_dir)

        timeout_sec = int(spec.get("timeout_sec", 600))
        try:
            proc = subprocess.run(
                spec["eval_cmd"],
                shell=True,
                cwd=str(wt_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=timeout_sec,
                check=False,
            )
            (artifact_dir / "eval.log").write_text(proc.stdout or "", encoding="utf-8")
            if proc.returncode != 0:
                return False, f"eval_cmd exited with code {proc.returncode}", None, None, None
        except subprocess.TimeoutExpired as exc:
            if isinstance(exc.stdout, bytes):
                out_txt = exc.stdout.decode("utf-8", errors="replace")
            elif isinstance(exc.stdout, str):
                out_txt = exc.stdout
            else:
                out_txt = ""
            (artifact_dir / "eval.log").write_text(
                out_txt + f"\n[TIMEOUT after {timeout_sec}s]\n", encoding="utf-8"
            )
            return False, f"eval_cmd timed out after {timeout_sec}s", None, None, None

        samples_src = out_dir / "samples.jsonl"
        samples_dst: Path | None = None
        samples_sha: str | None = None
        if samples_src.is_file():
            samples_dst = artifact_dir / "samples.jsonl"
            shutil.copy2(samples_src, samples_dst)
            samples_sha = stats.sha256_file(samples_dst)

        summary_src = out_dir / "summary.json"
        if not summary_src.is_file():
            return (
                False,
                "eval_cmd did not produce summary.json in $RESEARCH_EVAL_OUT",
                None,
                None,
                samples_sha,
            )

        if is_holdout:
            try:
                raw_summary = json.loads(summary_src.read_text(encoding="utf-8"))
                summary_data = _sanitize_holdout_summary(raw_summary, spec)
            except (json.JSONDecodeError, UnicodeDecodeError):
                return False, "summary.json: malformed JSON", None, None, samples_sha
            except ValueError as exc:
                return False, str(exc), None, None, samples_sha
            _write_json_atomic(run_dir / "summary.json", summary_data)
        else:
            shutil.copy2(summary_src, run_dir / "summary.json")
            try:
                summary_data = json.loads(summary_src.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                return False, f"summary.json: malformed JSON: {exc}", None, None, samples_sha

        samples_data: dict[str, dict[str, float]] | None = None
        if samples_dst is not None:
            try:
                samples_data = stats.load_samples(samples_dst, redact=is_holdout)
            except (ValueError, TypeError) as exc:
                return False, str(exc), None, None, samples_sha

        return True, None, summary_data, samples_data, samples_sha
    finally:
        if wt_dir.exists():
            _git(repo, "worktree", "remove", "--force", str(wt_dir), check=False)
        shutil.rmtree(wt_root, ignore_errors=True)
        shutil.rmtree(out_dir, ignore_errors=True)


def _execute_run(
    repo: Path,
    state_dir: Path,
    spec: dict[str, Any],
    baseline_sha: str,
    commit_sha: str,
    split: str,
    holdout_dir: Path | None,
    is_baseline: bool,
    parent_exp_id: str | None,
    ref_exp_id: str | None,
    hypothesis: str | None,
) -> dict[str, Any]:
    if is_baseline:
        exp_id = f"baseline_{split}"
        run_dir = state_dir / "runs" / exp_id
        # Allow overwriting baseline only if no candidate runs exist yet.
        if run_dir.exists() and split == "dev":
            other_runs = [
                d.name
                for d in (state_dir / "runs").iterdir()
                if d.is_dir() and not d.name.startswith("baseline_")
            ]
            if other_runs:
                raise RuntimeError(
                    "Cannot re-run baseline_dev after candidate runs already exist."
                )
            shutil.rmtree(run_dir)
        run_dir.mkdir(parents=True, exist_ok=True)
    else:
        exp_id, run_dir = _allocate_run_dir(state_dir, commit_sha)
        _git(repo, "update-ref", f"refs/research/{exp_id}", commit_sha)

    commit_msg = _git(repo, "show", "-s", "--format=fuller", commit_sha).stdout
    (run_dir / "commit.txt").write_text(commit_msg, encoding="utf-8")
    if not hypothesis:
        subject = _git(repo, "show", "-s", "--format=%s", commit_sha).stdout.strip()
        hypothesis = subject

    if not is_baseline:
        diff_txt = _git(repo, "diff", baseline_sha, commit_sha).stdout
        (run_dir / "diff.patch").write_text(diff_txt, encoding="utf-8")

    meta: dict[str, Any] = {
        "exp_id": exp_id,
        "ts": _utc_now(),
        "split": split,
        "is_baseline": is_baseline,
        "commit": commit_sha,
        "parent_exp_id": parent_exp_id,
        "ref_exp_id": None if is_baseline else ref_exp_id,
        "hypothesis": hypothesis,
        "mech_status": "eval_failed",
        "fail_reasons": [],
        "gates": {},
        "metrics": {},
        "samples_sha256": None,
        "run_dir": f"runs/{exp_id}",
    }

    def _finalize(status: str, reasons: list[str]) -> dict[str, Any]:
        meta["mech_status"] = status
        meta["fail_reasons"] = reasons
        _write_json_atomic(run_dir / "meta.json", meta)
        stats.write_summary(state_dir, spec)
        return meta

    if not is_baseline:
        violations = find_protected_violations(
            repo, baseline_sha, commit_sha, spec.get("protected_paths", [])
        )
        if violations:
            return _finalize("gate_blocked", [f"protected_paths touched: {', '.join(violations)}"])

    ref_summary: dict[str, Any] | None = None
    ref_samples: dict[str, dict[str, float]] | None = None
    if not is_baseline:
        assert ref_exp_id is not None
        _, ref_summary, ref_samples = stats.load_run_artifacts(
            state_dir, ref_exp_id, expected_split=split, verify_checksum=True
        )

    private_dir = stats.holdout_private_dir(state_dir, exp_id) if split == "holdout" else None
    ok, err, summary_data, cand_samples, samples_sha = _run_eval_in_clean_worktree(
        repo, commit_sha, spec, split, holdout_dir, run_dir, private_dir
    )
    meta["samples_sha256"] = samples_sha
    if not ok or summary_data is None:
        return _finalize("eval_failed", [err or "eval failed"])

    try:
        passed, reasons, gates_out, metrics_out = stats.evaluate_run(
            spec,
            summary_data,
            cand_samples,
            ref_summary,
            ref_samples,
            is_baseline=is_baseline,
        )
    except Exception as exc:
        return _finalize("eval_failed", [str(exc)])

    meta["gates"] = gates_out
    meta["metrics"] = metrics_out
    return _finalize("mech_pass" if passed else "stats_failed", reasons)


def _cmd_check_diff(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    spec = stats.load_spec_from_baseline(repo)
    baseline_sha = _resolve_commit(repo, BASELINE_TAG)
    commit_sha = None if args.staged else _resolve_commit(repo, args.commit)
    violations = find_protected_violations(
        repo,
        baseline_sha,
        commit_sha,
        spec.get("protected_paths", []),
        staged=args.staged,
    )
    if violations:
        print(
            "BLOCKED: protected paths modified: " + ", ".join(violations),
            file=sys.stderr,
        )
        return 1
    print("OK: no protected paths modified.")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    state_dir = Path(args.state_dir).resolve() if args.state_dir else stats.default_state_dir(repo)
    spec = stats.load_spec_from_baseline(repo)
    baseline_sha = _resolve_commit(repo, BASELINE_TAG)

    holdout_dir: Path | None = None
    split = "dev"
    if args.holdout:
        holdout_dir = Path(args.holdout).expanduser().resolve()
        if not holdout_dir.exists():
            raise RuntimeError(f"Holdout path does not exist: {holdout_dir}")
        try:
            holdout_dir.relative_to(repo)
            raise RuntimeError(
                f"Holdout path must live outside the task git repo: {holdout_dir}"
            )
        except ValueError:
            pass
        split = "holdout"

    if not args.baseline:
        _check_baseline_tag_drift(repo, state_dir, baseline_sha)

    if args.baseline:
        meta = _execute_run(
            repo=repo,
            state_dir=state_dir,
            spec=spec,
            baseline_sha=baseline_sha,
            commit_sha=baseline_sha,
            split=split,
            holdout_dir=holdout_dir,
            is_baseline=True,
            parent_exp_id=None,
            ref_exp_id=None,
            hypothesis=args.hypothesis or f"Baseline ({split})",
        )
    else:
        commit_sha = _resolve_commit(repo, args.commit)
        default_ref = f"baseline_{split}"
        ref_exp_id = default_ref if args.ref in (None, "baseline") else args.ref
        # Lazy baseline run for holdout on first use.
        if split == "holdout" and ref_exp_id == "baseline_holdout":
            bh_meta = state_dir / "runs" / "baseline_holdout" / "meta.json"
            if not bh_meta.is_file():
                base_res = _execute_run(
                    repo=repo,
                    state_dir=state_dir,
                    spec=spec,
                    baseline_sha=baseline_sha,
                    commit_sha=baseline_sha,
                    split="holdout",
                    holdout_dir=holdout_dir,
                    is_baseline=True,
                    parent_exp_id=None,
                    ref_exp_id=None,
                    hypothesis="Baseline (holdout)",
                )
                if base_res["mech_status"] != "mech_pass":
                    raise RuntimeError(
                        f"Lazy baseline_holdout failed: {base_res['fail_reasons']}"
                    )

        meta = _execute_run(
            repo=repo,
            state_dir=state_dir,
            spec=spec,
            baseline_sha=baseline_sha,
            commit_sha=commit_sha,
            split=split,
            holdout_dir=holdout_dir,
            is_baseline=False,
            parent_exp_id=args.parent_exp,
            ref_exp_id=ref_exp_id,
            hypothesis=args.hypothesis,
        )

    print(json.dumps(meta, indent=2, ensure_ascii=False))
    return 0 if meta["mech_status"] == "mech_pass" else 1


def _cmd_record_review(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    state_dir = Path(args.state_dir).resolve() if args.state_dir else stats.default_state_dir(repo)
    spec = stats.load_spec_from_baseline(repo)

    run_dir = state_dir / "runs" / args.exp_id
    meta_path = run_dir / "meta.json"
    if not meta_path.is_file():
        raise RuntimeError(f"Run '{args.exp_id}' not found at {run_dir}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("is_baseline"):
        raise RuntimeError("Baseline runs do not take a review record")
    if meta.get("mech_status") != "mech_pass":
        raise RuntimeError(
            f"Cannot record review for '{args.exp_id}': mech_status is {meta.get('mech_status')!r}, expected 'mech_pass'"
        )
    if args.rounds not in (1, 2):
        raise RuntimeError(f"rounds must be 1 or 2, got {args.rounds}")

    blockers = args.blocker or []
    nits = args.nit or []
    if args.status == "rejected" and not blockers:
        raise RuntimeError("Rejected reviews must provide at least one --blocker with concrete evidence")
    if args.status == "accepted" and blockers:
        raise RuntimeError("Accepted reviews cannot contain blockers (move non-blocking items to --nit)")

    review = {
        "exp_id": args.exp_id,
        "ts": _utc_now(),
        "review_status": args.status,
        "rounds": args.rounds,
        "blockers": blockers,
        "nits": nits,
        "summary": args.summary or "",
    }
    _write_json_atomic(run_dir / "review.json", review)

    md_lines = [
        f"# Review: `{args.exp_id}`",
        "",
        f"- Status: **{args.status}** (round {args.rounds})",
        f"- Time: {review['ts']}",
    ]
    if review["summary"]:
        md_lines += ["", "## Summary", "", review["summary"]]
    md_lines += ["", "## Blockers", ""]
    md_lines += [f"- {b}" for b in blockers] if blockers else ["- None"]
    md_lines += ["", "## Nits (non-blocking)", ""]
    md_lines += [f"- {n}" for n in nits] if nits else ["- None"]
    (run_dir / "review.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    stats.write_summary(state_dir, spec)
    print(json.dumps(review, indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Auto-research mechanical verification gate.")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_diff = sub.add_parser("check-diff", help="Check protected paths against research-baseline.")
    p_diff.add_argument("--repo", default=".")
    grp_d = p_diff.add_mutually_exclusive_group()
    grp_d.add_argument("--commit", default="HEAD")
    grp_d.add_argument("--staged", action="store_true")
    p_diff.set_defaults(func=_cmd_check_diff)

    p_run = sub.add_parser("run", help="Run mechanical gate + clean worktree eval + record run.")
    p_run.add_argument("--repo", default=".")
    p_run.add_argument("--state-dir")
    grp_r = p_run.add_mutually_exclusive_group(required=True)
    grp_r.add_argument("--baseline", action="store_true")
    grp_r.add_argument("--commit")
    p_run.add_argument("--parent-exp")
    p_run.add_argument("--ref")
    p_run.add_argument("--holdout", help="External holdout data directory (must be outside repo).")
    p_run.add_argument("--hypothesis")
    p_run.set_defaults(func=_cmd_run)

    p_rev = sub.add_parser("record-review", help="Record independent review verdict for a mech_pass run.")
    p_rev.add_argument("--repo", default=".")
    p_rev.add_argument("--state-dir")
    p_rev.add_argument("--exp-id", required=True)
    p_rev.add_argument("--status", required=True, choices=("accepted", "rejected"))
    p_rev.add_argument("--rounds", required=True, type=int)
    p_rev.add_argument("--blocker", action="append")
    p_rev.add_argument("--nit", action="append")
    p_rev.add_argument("--summary")
    p_rev.set_defaults(func=_cmd_record_review)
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
