---
name: model-router
description: 评估批量外部模型调用的并发需求，查询 Model Router 的实时模型容量，并在用户确认目标模型和并发数后发起异步请求。用于批量 LLM 请求、并发推理、model router 或 my_router 任务。
---

# Model Router

当任务需要批量调用外部模型时，使用此 Skill。服务兼容 OpenAI API：

```text
http://29.177.194.199:8000/v1
```

## 环境初始化

每次使用时，先检查当前项目根目录的 `.env`：

1. 若 `.env` 已包含下列变量，执行 `source .env` 后继续。
2. 若 `.env` 不存在或配置不完整，先让用户确认：
   - `MODEL_ROUTER_API_KEY`；
   - `OPENAI_BASE_URL`，默认 `http://29.177.194.199:8000/v1`；
   - `MODEL_ROUTER_USER`，填写用户自己的英文名，仅用于后台监控。
3. 用户确认后创建或补全 `.env`。已有 `.env` 时保留其他配置，不得整文件覆盖。
4. 不在回复、命令输出或日志中回显 API Key。

首次使用还需安装客户端：

```bash
pip install openai
```

生成的 `.env` 使用以下格式：

```bash
export MODEL_ROUTER_API_KEY="<用户配置的 API Key>"
export OPENAI_API_KEY="${MODEL_ROUTER_API_KEY}"
export OPENAI_BASE_URL="<用户确认的服务地址>"
export MODEL_ROUTER_USER="<用户自己的英文名>"
```

创建或更新后执行：

```bash
chmod 600 .env
source .env
```

后续每次调用 Router 前都先执行 `source .env`。密钥只能从环境变量读取，不得写入
Skill、业务代码、命令参数、输入数据或日志。

## 必须遵循的流程

### 1. 评估任务并发需求

先确认请求总数、可独立执行的请求数以及必须串行的阶段，据此给出最大有效并发和建议
并发。若任务没有批量并发调用的收益，不使用 Router。

### 2. 查询当前模型和并发

在发送任何推理请求前执行：

```bash
source .env

python3 - <<'PY'
import asyncio
import os

from openai import AsyncOpenAI


async def main():
    client = AsyncOpenAI(
        api_key=os.environ["MODEL_ROUTER_API_KEY"],
        base_url=os.getenv(
            "OPENAI_BASE_URL",
            "http://29.177.194.199:8000/v1",
        ),
    )
    models = await client.models.list()
    for model in models.data:
        capacity = (model.model_extra or {}).get("capacity", {})
        print(f"{model.id}\tavailable={capacity.get('available')}")
    await client.close()


asyncio.run(main())
PY
```

展示全部模型 ID 及其 `available`。该值是查询时刻的共享余量，不代表已经预留的
并发。`auto` 会在已部署模型间自动路由；需要固定模型时，使用查询结果中的具体模型
ID。

### 3. 向用户确认

向用户展示：

- 请求总数和最大有效并发；
- 当前模型及其实时 `available`；
- 建议的目标模型和并发数。

必须让用户明确确认目标模型 ID 和并发数。两项未同时确认前，不得发送推理请求。

## 可选操作：查询当前 user 的服务占用

仅在需要检查当前有哪些 user 正在占用哪些服务以及对应并发时执行：

```bash
source .env

python3 - <<'PY'
import json
import os
import urllib.request

base_url = os.getenv(
    "OPENAI_BASE_URL",
    "http://29.177.194.199:8000/v1",
).rstrip("/")
request = urllib.request.Request(
    f"{base_url}/router/status",
    headers={
        "Authorization": f"Bearer {os.environ['MODEL_ROUTER_API_KEY']}",
    },
)

with urllib.request.urlopen(request) as response:
    providers = json.load(response)["providers"]

print("user\tprovider\tin_flight")
for provider, status in providers.items():
    for user, in_flight in status.get("users", {}).items():
        print(f"{user}\t{provider}\t{in_flight}")
PY
```

输出中的 `in_flight` 是该 user 在对应 provider 上查询时刻的瞬时并发，只统计经过
当前 Router 进程且尚未结束的请求。没有运行中请求时只输出表头。服务总并发、上限和
剩余并发分别查看状态响应中的 `in_flight`、`max_concurrency` 和 `available`。

## 异步调用示例

仅在用户确认后，将 `MODEL`、`CONCURRENCY` 和 `PROMPTS` 替换为任务实际值：

```python
import asyncio
import os

from openai import AsyncOpenAI

MODEL = "<用户确认的模型 ID>"
CONCURRENCY = 4
PROMPTS = ["问题一", "问题二", "问题三"]


async def main():
    semaphore = asyncio.Semaphore(CONCURRENCY)
    client = AsyncOpenAI(
        api_key=os.environ["MODEL_ROUTER_API_KEY"],
        base_url=os.getenv(
            "OPENAI_BASE_URL",
            "http://29.177.194.199:8000/v1",
        ),
    )

    async def request(prompt):
        async with semaphore:
            response = await client.chat.completions.create(
                model=MODEL,
                user=os.environ["MODEL_ROUTER_USER"],
                messages=[{"role": "user", "content": prompt}],
            )
            return response.choices[0].message.content

    results = await asyncio.gather(*(request(prompt) for prompt in PROMPTS))
    await client.close()
    print(results)


asyncio.run(main())
```
