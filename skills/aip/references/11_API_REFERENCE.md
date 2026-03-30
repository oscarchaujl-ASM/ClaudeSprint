# AIP/AIS — API & SDK Quick Reference

All CLI commands, Python SDK imports, API endpoints, and environment variables in one place.

---

## Platform URLs

| Environment | URL |
|---|---|
| **AIS Live** | https://ais.mlp.shopee.io/projects/list |
| **AIS Non-live** | https://ais.mlp.test-stable.shopee.io/projects/list |
| **Compass LLMs** | https://compass.llm.shopee.io/ |
| **Batch Inference API base** | https://ais.mlp.shopee.io/api/batch-inference-api/v1 |
| **Example service base** | http://sg10.aip.mlp.shopee.io/services/{SERVICE_ID}/ |

---

## CLI — Installation & Login

```bash
# Install AIS CLI + rclone
pip3 install -U shopee-ais -i https://pypi.garenanow.com/simple/ && \
curl https://rclone.org/install.sh | sudo bash

# Login (live)
ais login --email user@shopee.com --token TOKEN --host https://ais.mlp.shopee.io

# Login (non-live)
ais login --email user@shopee.com --token TOKEN --host https://ais.mlp.test-stable.shopee.io
```

**Get your token:** AIS UI → Profile icon (top right) → Personal Access Token → Generate New Token

---

## CLI — Model Repo

```bash
# Upload model
ais model upload \
  --model_id=MODEL_ID \
  --version_name="v1.0" \
  --version_desc="description" \
  --file="./model_dir/" \
  --project=PROJECT_ID \
  --enable_sync

# Download model
ais model download \
  --model_id=MODEL_ID \
  --version_id=VERSION_ID \
  --output_path="./downloaded_model/" \
  --project=PROJECT_ID

# Sync model across regions
ais model sync \
  --model_id MODEL_ID \
  --project PROJECT_ID \
  --version_id VERSION_ID
```

---

## CLI — Training Experiments

```bash
# Create experiment run
ais training create run \
  --experiment=EXPERIMENT_ID \
  --project=PROJECT_ID \
  --run-name="run-name" \
  --run-description="description" \
  --image-address="registry.example.com/image:tag" \
  --entrypoint="bash /home/work/train.sh" \
  --suit=RESOURCE_SUIT_ID \
  --instances=2 \
  --shm=1024 \
  --filesystem=FS_ID1,FS_ID2

# Batch stop experiment runs
ais training stop run \
  --project=PROJECT_ID \
  --experiment=EXPERIMENT_ID \
  --run=RUN_ID1,RUN_ID2

# Execute command inside a running instance
ais training exec INSTANCE_NAME \
  --project=PROJECT_ID \
  --run=RUN_ID \
  -- bash -c "your command"
```

---

## CLI — Dataset

```bash
# General pattern
ais data <action> <resource> [args...] [flags...]

# Example: list datasets
ais data list dataset --project=PROJECT_ID
```

---

## API Endpoints (HTTP)

### Service Invocation

```bash
# Generate endpoint
POST http://{SERVICE_ENDPOINT}/services/{SERVICE_ID}/generate
Content-Type: application/json
Authorization: Bearer {API_KEY}
Body: {"data": {"question": "your question"}}

# OpenAI-compatible chat completions
POST http://{SERVICE_ENDPOINT}/v1/chat/completions
Content-Type: application/json
Authorization: Bearer {API_KEY}
Body: {"model": "service-model-name", "messages": [...]}

# Batch inference API
POST https://ais.mlp.shopee.io/api/batch-inference-api/v1/batches
Content-Type: application/json
Authorization: Bearer {API_KEY}
```

### Webhook Trigger

```bash
POST https://ais.mlp.shopee.io/webhook/{WORKFLOW_ID}
Content-Type: application/json
Body: {"key": "value"}  # custom payload
```

---

## Python SDK — AIS Platform

```python
# Install
pip install shopee-ais -i https://pypi.garenanow.com/simple/

# Core imports
from shopee_ais import Client
from shopee_ais.models import Dataset, Model, Experiment
from shopee_ais.workflow import Workflow

# Dataset
from shopee_ais.dataset import Dataset, DataLoader
dataset = Dataset.load(dataset_id="123")
loader = DataLoader(dataset, batch_size=32)
```

---

## Python SDK — Experiment Tracking (aip-metriclog)

```python
# Install
pip install aip-metriclog -i https://pypi.garenanow.com/simple/

# Usage in training script
from aip_metriclog import MetricLogger

logger = MetricLogger()

# Log metrics
logger.log_metric("loss", 0.45, step=100)
logger.log_metric("accuracy", 0.92, step=100)
logger.log_metric("custom_metric", 0.75, step=100)

# Log hyperparameters
logger.log_param("learning_rate", 0.001)
logger.log_param("batch_size", 32)
logger.log_param("epochs", 10)
```

---

## Python SDK — MaaS (OpenAI-Compatible)

```python
from openai import OpenAI

client = OpenAI(
    api_key="<your-ais-api-key>",
    base_url="http://{SERVICE_ENDPOINT}"
)

# Single request
response = client.chat.completions.create(
    model="compass-model-name",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Summarize this text: ..."}
    ]
)
print(response.choices[0].message.content)

# Streaming
for chunk in client.chat.completions.create(
    model="compass-model-name",
    messages=[{"role": "user", "content": "Hello"}],
    stream=True
):
    print(chunk.choices[0].delta.content, end="", flush=True)
```

---

## Python SDK — Batch Inference

```python
from openai import OpenAI
import time

client = OpenAI(
    api_key="<your-ais-api-key>",
    base_url="https://ais.mlp.shopee.io/api/batch-inference-api/v1"
)

# 1. Upload batch file
with open("batch.jsonl", "rb") as f:
    file_obj = client.files.create(file=f, purpose="batch")

# 2. Create batch job
batch = client.batches.create(
    input_file_id=file_obj.id,
    endpoint="/v1/chat/completions",
    completion_window="24h"
)

# 3. Poll for completion
while True:
    batch = client.batches.retrieve(batch.id)
    print(f"Status: {batch.status} | {batch.request_counts}")
    if batch.status in ("completed", "failed", "expired"):
        break
    time.sleep(30)

# 4. Retrieve results
if batch.status == "completed":
    results = client.batches.retrieve_results(batch.id)
    for result in results:
        print(result.custom_id, result.response.body.choices[0].message.content)
```

---

## Python SDK — HDFS Access

```python
import pyarrow.parquet as pq
import pyarrow.fs as fs
import pyarrow as pa

# Connect
hdfs = fs.HadoopFileSystem(host="namenode", port=9000)

# Read parquet
table = pq.read_table("hdfs://R2/your/path/table", filesystem=hdfs)
df = table.to_pandas()

# Write parquet
pq.write_table(
    pa.Table.from_pandas(df),
    "hdfs://R2/your/output/result.parquet",
    filesystem=hdfs
)
```

---

## Python SDK — HuggingFace Download

```python
from huggingface_hub import login, hf_hub_download
import subprocess

# Login
login("<your-hf-token>")

# Clone repo skeleton (skip large files)
subprocess.run(
    "GIT_LFS_SKIP_SMUDGE=1 git clone https://huggingface.co/<org>/<model> /home/work/hf/",
    shell=True, check=True
)

# Download large model file
hf_hub_download(
    repo_id="<org>/<model>",
    filename="model.safetensors",
    cache_dir="/home/work/hf/"
)
```

---

## Environment Variables

### In Training Runs

```bash
AIS_RUN_ID           # Unique run identifier — use in output file paths
AIS_EXPERIMENT_ID    # Experiment ID
AIS_PROJECT_ID       # Project ID
AIS_ZONE             # Compute zone (datacenter)
AIS_IMAGE            # Container image used for this run
```

### In Service Pods (MaaS)

```bash
podName                  # Full Kubernetes pod name
POD_IP                   # Pod's IP address
AIP_SERVICE_NAME         # Service name (e.g., "fraud-detector-v2")
AIP_SERVICE_VERSION      # Version (e.g., "0.0.8")
AIP_DEVELOPMENT_ENV      # prod / grey / nonlive
AIP_SERVICE_ID           # Integer service ID
AIP_SERVICE_CLUSTER      # Cluster name (e.g., "kube-aip-inference1-sg-sg10-live")
```

---

## Batch JSONL Format Reference

```jsonl
{"custom_id": "req-001", "method": "POST", "url": "/v1/chat/completions", "body": {"model": "MODEL_NAME", "messages": [{"role": "system", "content": "SYSTEM_PROMPT"}, {"role": "user", "content": "USER_MESSAGE"}]}}
```

**Required fields:**
- `custom_id` — unique identifier for result matching
- `method` — always `"POST"`
- `url` — always `"/v1/chat/completions"`
- `body.model` — model name
- `body.messages` — message array

**Limits:** max 50,000 lines per file; max 200 MB per file

---

## Shopee Internal Registries

| Registry | URL |
|---|---|
| PyPI mirror | https://pypi.garenanow.com/simple/ |
| Git | https://git.garena.com/ |
| AIS SDK examples | https://git.garena.com/shopee/MLP/aip-public/ray-user-guide |
