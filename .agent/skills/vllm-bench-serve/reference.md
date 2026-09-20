# vLLM Bench Serve Reference

Read this file after the user confirms the test.

## Endpoint configuration

Text/chat task:

```bash
vllm bench serve \
  --backend openai-chat \
  --base-url "${BASE_URL}" \
  --endpoint /v1/chat/completions \
  --model "${MODEL}" \
  --dataset-name custom \
  --dataset-path "${DATASET}" \
  --skip-chat-template \
  --custom-output-len -1
```

For authentication, add:

```bash
--header "Authorization=Bearer ${API_KEY}"
```

Other common backend/endpoint pairs:

- Completion: `openai` and `/v1/completions`
- Embedding: `openai-embeddings` and `/v1/embeddings`
- Audio transcription: `openai-audio` and `/v1/audio/transcriptions`
- Rerank: use the backend and endpoint exposed by the target server

Always check the installed version's `vllm bench serve --help`.

## Dataset conversion

In commands below, replace `<skill-dir>` with the directory containing
`SKILL.md`.

Direct prompt field:

```bash
python <skill-dir>/scripts/prepare_dataset.py \
  raw.jsonl task.jsonl \
  --prompt-field prompt \
  --default-output-tokens 256
```

Composite task prompt:

```text
# task-template.txt
请根据以下上下文回答问题。

上下文：
{context}

问题：
{question}
```

```bash
python <skill-dir>/scripts/prepare_dataset.py \
  raw.jsonl task.jsonl \
  --template-file task-template.txt \
  --output-field max_tokens \
  --manifest task-dataset-identity.json
```

The output is UTF-8 JSONL:

```json
{"prompt":"...","output_tokens":256}
```

The script validates records and emits a manifest with source/output hashes.
Review sampled prompts manually before sending them to the service.

## Benchmark identity

```bash
python <skill-dir>/scripts/capture_identity.py \
  --output "${RUN_DIR}/benchmark-identity.json"
```

Do this from the exact environment used to invoke the benchmark.

## Load controls

`--request-rate R` sets mean arrivals per second. Finite rate uses random
inter-arrival times; default `--burstiness 1.0` is Poisson-like.

- `burstiness < 1`: more bursty
- `burstiness = 1`: Poisson
- `burstiness > 1`: more uniform
- `request-rate inf`: submit without arrival delay

`--max-concurrency N` limits in-flight requests. Under finite request rate, a
small concurrency cap can make achieved QPS lower than requested QPS.

## Recommended stages

### Smoke

```bash
vllm bench serve <endpoint-and-dataset-args> \
  --num-prompts 5 \
  --request-rate 1 \
  --max-concurrency 1 \
  --save-result --save-detailed \
  --result-dir "${RUN_DIR}" \
  --result-filename smoke.json
```

Do not continue unless every request succeeds and request/response shapes are
correct.

### Baseline

```bash
vllm bench serve <endpoint-and-dataset-args> \
  --num-prompts 200 \
  --num-warmups 20 \
  --request-rate inf \
  --max-concurrency 1 \
  --seed 42 \
  --save-result --save-detailed
```

### Production-like QPS

```bash
vllm bench serve <endpoint-and-dataset-args> \
  --num-prompts 1000 \
  --num-warmups 30 \
  --request-rate "${QPS}" \
  --burstiness 1.0 \
  --max-concurrency "${CONCURRENCY}" \
  --seed 42 \
  --save-result --save-detailed
```

Increase QPS progressively and inspect each stage before continuing.

### Saturation by concurrency

Run only when saturation testing is part of the confirmed goal:

```bash
vllm bench serve <endpoint-and-dataset-args> \
  --num-prompts 1000 \
  --num-warmups 30 \
  --request-rate inf \
  --max-concurrency "${CONCURRENCY}" \
  --seed 42 \
  --save-result --save-detailed
```

Never omit `--max-concurrency` in a saturation test.

### Goodput

When the user supplies SLOs:

```bash
--goodput ttft:500 tpot:50 e2el:10000
```

Values are milliseconds. Goodput counts requests that satisfy all supplied
request-level SLOs per second.

### Percentiles and plots

```bash
--percentile-metrics ttft,tpot,itl,e2el \
--metric-percentiles 50,90,95,99 \
--plot-timeline \
--plot-dataset-stats
```

## Metric definitions

- TTFT: request start to first streamed output; includes network and server
  queue/prefill time.
- ITL: gap between consecutive streamed outputs, aggregated across requests.
- TPOT: `(E2E - TTFT) / (output tokens - 1)` per request, then aggregated.
- E2E: request start to final streamed output.
- Request throughput: successful requests divided by benchmark duration.
- Output token throughput: generated tokens divided by duration.
- Goodput: requests per second satisfying all specified SLOs.

With speculative decoding, one stream chunk may contain multiple tokens. ITL
and TPOT can therefore diverge.

## Interpretation

The highest token throughput is not necessarily usable capacity. Prefer the
highest load point where:

- success rate remains acceptable;
- achieved QPS tracks target QPS;
- latency remains within user-provided SLOs;
- server queue and memory do not grow without recovery;
- the benchmark client is not saturated.

Without user-provided SLOs, report observed curves and the onset of rapid
latency/error growth. Do not invent a pass threshold.

## Comparison controls

Keep these fixed:

- task dataset and SHA256;
- seed and request count;
- generation parameters and EOS behavior;
- endpoint/backend and chat-template handling;
- model, precision, parallelism, and serving configuration;
- benchmark package/version and client location.

Run important points at least three times when time and cost allow. Report the
median and variability instead of selecting the best run.

## Stop conditions

Stop immediately on user request or clear service instability. Unless the user
provides different thresholds, do not increase load after repeated timeouts,
server restarts/OOM, sustained request failures, or obvious production impact.

## Report outline

```markdown
# Model Service Benchmark

## Task and target
- Confirmed task:
- Target service:
- Key assumptions:

## Benchmark identity
- Suite/command/version:
- Python and environment:
- Fork/commit/local changes:

## Dataset
- Source and mapping:
- Record count/SHA256:
- Input/output length distribution:

## Workload
- Stages and exact commands:
- Generation parameters:
- User-provided SLOs:

## Results
- Success/failure:
- Request/output-token throughput:
- P50/P95/P99 TTFT, TPOT, ITL, E2E:
- Goodput:

## Conclusion
- Observed capacity:
- Bottleneck and limitations:
- Production recommendation, if supported:
```
