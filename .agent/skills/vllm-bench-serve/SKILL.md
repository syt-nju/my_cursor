---
name: vllm-bench-serve
description: Plans and executes user-confirmed performance tests for OpenAI-compatible LLM services with vLLM bench serve, including environment reuse, task dataset conversion, progressive load generation, metrics collection, and reporting. Use when the user asks to benchmark, load test, stress test, measure QPS, concurrency, TTFT, TPOT, ITL, throughput, or goodput of a model serving endpoint.
---

# vLLM Bench Serve

Use `vllm bench serve` to measure serving performance for a user-provided task.
It measures latency, throughput, success rate, and goodput; it does not score
answer correctness.

## 1. Confirm the task before execution

Understand:

- the task being tested;
- the intended outcome, such as capacity discovery, SLO validation, or service
  comparison;
- the target service or configuration;
- constraints the user explicitly gives.

Infer routine details from the task and repository. Do not make the user choose
every CLI flag. Ask only when missing information blocks execution or creates a
production risk.

Before installing anything, accessing the endpoint, or sending any request,
send a concise proposal:

```text
我理解的测试需求：
- 任务和目标：...
- 目标服务：...
- 方案：复用现存环境，使用 vLLM bench serve，从低负载逐步测试...
- 关键假设：...
- 输出：Benchmark 身份、吞吐、延迟、成功率和结论。

请确认是否按此开始。
```

Proceed only after explicit confirmation. Reconfirm only when changing the
target or materially increasing load, duration, or production risk.

## 2. Reuse an existing environment

After confirmation, inspect the active environment, project `.venv`, uv/Conda
configuration, and known shared benchmark environments. Reuse the first
compatible environment that supports:

```bash
vllm bench serve --help
```

Do not create or upgrade an environment when a compatible one exists. If none
exists, stop before benchmarking and report that fact. Do not install or build
an environment by default. Either:

- hand environment creation or compatibility repair to `$setup-training-env`,
  then resume only after that skill returns a validated environment; or
- obtain explicit user approval for a narrowly scoped `vllm[bench]` install in
  a named existing environment, including the target path and version.

Creating a new environment, selecting a training/serving stack, or resolving
CUDA/framework compatibility remains `$setup-training-env` work even when the
benchmark is the reason the environment is needed.

Always report:

- benchmark suite: `vLLM Benchmark CLI`;
- command: `vllm bench serve`;
- vLLM version and executable;
- Python version, executable, environment type, and environment path;
- repository commit and local modifications when using a fork.

Run `scripts/capture_identity.py` to save this information.

## 3. Prepare task data

Prefer sanitized real requests. Convert source JSON or JSONL to UTF-8 JSONL:

```json
{"prompt":"complete task input","output_tokens":256}
```

Each line must contain a non-empty string `prompt` and a positive integer
`output_tokens`. The latter is the request's maximum output token count.

Use `scripts/prepare_dataset.py`. Select either a direct source prompt field or
a template file that combines fields such as context and question. Preserve the
production task shape and input-length distribution. Do not include credentials
or user-identifying data.

For `--dataset-name custom --custom-output-len -1`, every row needs
`output_tokens`. Save the generated dataset manifest and SHA256.

The built-in custom text dataset represents one independent user prompt. It
does not faithfully replay system roles, multi-turn messages, per-request
tools, retries, or sessions. If those affect the task, use a supported dataset,
extend the loader, or choose a request-replay tool; state the limitation.

With `--backend openai-chat`, pass `--skip-chat-template` so the server applies
its chat template. Check `--help`; older vLLM versions may call this
`--custom-skip-chat-template`.

## 4. Build the test plan

Choose only stages relevant to the user's goal:

1. Smoke: five requests at concurrency 1.
2. Warmup: 20–50 representative requests.
3. Baseline: concurrency 1.
4. Capacity: progressively sweep QPS or concurrency.
5. Burst: lower `--burstiness` only when burst handling matters.
6. Stability: sustained traffic only when endurance matters.

Start conservatively. Never begin with unbounded concurrency. Use finite
`--request-rate` for production-like Poisson arrivals and
`--request-rate inf --max-concurrency N` only for explicitly intended
saturation tests.

Keep dataset, seed, generation parameters, endpoint path, and service
configuration fixed across comparisons. Preserve natural EOS for task-realistic
tests; use fixed output length plus `--ignore-eos` only for controlled engine
comparisons.

If the user provides SLOs, configure `--goodput` and evaluate against them. If
not, report curves and observed capacity without inventing pass/fail criteria.

See [reference.md](reference.md) for command patterns and metric definitions.

## 5. Execute and monitor

Perform endpoint preflight and smoke test before load. Stop and diagnose before
continuing if requests fail or their shape is wrong.

Save aggregate and per-request results with:

```text
--save-result --save-detailed
--percentile-metrics ttft,tpot,itl,e2el
--metric-percentiles 50,90,95,99
```

Monitor service logs and available server metrics during the run. Do not assume
local GPU access; use logs and monitoring information available from the user
or service. Stop on service instability, sustained errors/timeouts, unexpected
production impact, or user request.

After every stage, inspect the result before increasing load. The client must
not be CPU, connection, or network bound.

## 6. Report

Include:

- the confirmed task, target, and key assumptions;
- Benchmark identity and environment;
- source-data mapping, target dataset count, and SHA256;
- exact commands and load stages;
- request success/failure counts;
- request and token throughput;
- P50/P95/P99 TTFT, TPOT, ITL, and E2E;
- goodput when SLOs exist;
- server/client bottlenecks and test limitations;
- maximum observed capacity and a production recommendation only when the
  evidence supports one.

Do not call maximum token throughput “production capacity” when latency,
success rate, or client saturation invalidates it.

## Resources

- [reference.md](reference.md): command patterns, metrics, and reporting details
- `scripts/prepare_dataset.py`: convert and validate task data
- `scripts/capture_identity.py`: record Benchmark and environment identity
