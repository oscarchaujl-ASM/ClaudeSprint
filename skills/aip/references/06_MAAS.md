# MaaS — Online Serving & Batch Inference

Covers Model as a Service (MaaS), online service deployment, API invocation, billing (TU/TPM), HPA, CI/CD, and batch inference.

---

## MaaS Overview

**MaaS = Model as a Service.** AIS's production inference serving module.

- **Primary target:** Large language models (CompassLLMs + open-source)
- **Access:** Currently whitelist-only → contact kexin.wu@shopee.com
- **Navigation:** MAAS → Model Deployment → Online Service

**What MaaS solves:**

| Problem | MaaS solution |
|---|---|
| Hard to deploy | Unified one-click deployment |
| Hard to operate | Auto-scaling + request scheduling |
| Hard to bill | Transparent TU/TPM billing |
| Hard to govern | Multi-level monitoring and controls |

---

## Billing: TU vs TPM

### TU — Token Unit (Postpaid / Default)

- Pay only for what you use
- Possible request queuing under load
- Good for: experiments, POCs, variable/unpredictable traffic
- Formula: `TUs = tokens ÷ normalization_factor`

### TPM — Token Units Per Minute (Prepaid)

- Pre-allocate guaranteed capacity
- No queuing; SLA-grade low latency
- Good for: production workloads, predictable traffic
- Formula: `TPM consumed = TUs consumed in that minute`
- Requires: budget approval → tenant admin allocates to project → configure service with TPM

### Normalization Coefficient

A model-specific factor reflecting computational complexity. Input and output have **separate** coefficients.

**Example:**
- Input: 2,000 tokens ÷ normalization factor 2.0 = 1,000 TU
- Output: 1,000 tokens ÷ normalization factor 0.5 = 2,000 TU
- **Total: 3,000 TU**

| Mode | Billing | Characteristics |
|---|---|---|
| **Default** | TU (postpaid) | Flexible cost, possible queuing |
| **Normal** | TPM (prepaid) | Low latency, guaranteed capacity |

To apply for TPM quota: see [09_INFRASTRUCTURE.md — TPM Quota](09_INFRASTRUCTURE.md)

---

## Creating an Online Service

**Navigation:** MAAS / Model Deployment / Online Service → **+New Service**

### Basic Info

| Field | Description |
|---|---|
| Service Name | Identifier |
| Description | Purpose/notes |
| Edit Permission | Team members who can modify |
| Notification | Seatalk alerts on status change |

### Service Info

| Parameter | Description |
|---|---|
| Model | Select version from Model Repo |
| BaseModel HuggingFace ID | Required for commercial use approval |
| Protocol Type | HTTP only (currently) |

**Model requirements for deployment:**
- Upload Status = **Checked**
- Availability Status = **Ready**
- Commercial Use Approval ≠ **Disapproved**
- For P0/P1 services: model must have **backup enabled**

### Billing Method

**Billed by TU (Default):**
- No quota needed; automatic TU calculation per request
- Suitable for variable traffic

**Use TPM Quota:**
- Requires pre-allocated TPM budget
- Specify standardized TPM allocation
- Platform provides TPM calculator

---

## Service Deployment & Management

### Deployment
- Automatic once service is created
- Status: Deploying → Running (ready for API calls)
- **HPA (Horizontal Pod Autoscaling):** Automatically scales replicas based on load
  - Configurable min/max replicas
  - Scales on request rate, latency, resource utilization
  - Gradual scale-up/down to avoid thrashing

### Management Operations
- View service status (deploying, running, failed)
- Monitor health (request rate, error rate, latency p50/p95/p99)
- Update configuration
- Scale replicas manually
- Rollback to previous version
- Delete service

### Official Environment Variables (in Service Pods)

```bash
podName                  # Instance pod name
POD_IP                   # Pod IP address
AIP_SERVICE_NAME         # Service name
AIP_SERVICE_VERSION      # Service version (e.g., "0.0.8")
AIP_DEVELOPMENT_ENV      # prod / grey / nonlive
AIP_SERVICE_ID           # Service ID (integer)
AIP_SERVICE_CLUSTER      # Cluster name
```

---

## Service Invocation

### Authentication

**API Key creation:**
1. Navigate to **Tools → API Key**
2. Click **Create Key**
3. Fill in Project ID and description
4. Enable key for use

- API Keys are **scoped per project**
- Max **2 API Keys per project**

### Method 1: Generate Interface

```bash
curl -X POST http://{SERVICE_ENDPOINT}/services/{SERVICE_ID}/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer {API_KEY}" \
  -d '{"data": {"question": "Your question here"}}'
```

**Response:**
```json
{
  "response": "Model response",
  "usage": {
    "prompt_tokens": 100,
    "completion_tokens": 50,
    "total_tokens": 150
  }
}
```

### Method 2: OpenAI-Compatible Interface

```bash
curl -X POST http://{SERVICE_ENDPOINT}/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer {API_KEY}" \
  -d '{
    "model": "compass-model-name",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Hello"}
    ]
  }'
```

**Python with OpenAI SDK:**
```python
from openai import OpenAI

client = OpenAI(
    api_key="<ais-api-key>",
    base_url="http://{SERVICE_ENDPOINT}"
)

response = client.chat.completions.create(
    model="compass-model-name",
    messages=[
        {"role": "user", "content": "Hello, what can you do?"}
    ]
)
print(response.choices[0].message.content)
```

**Note:** OpenAI-compatible interface supports both stream and non-stream modes. Existing OpenAI integrations work directly.

---

## Customized Service (Non-preset Models)

Deploy custom or proprietary models (not just CompassLLMs):
- Requires Docker image with your inference server
- Custom entry points and logic
- Use cases: proprietary models, specialized domains, ensemble inference
- No auto-configuration — full control required

---

## Service CI/CD

Automate model testing and deployment using Workflow module:

```
Trigger (new model version in repo)
  ↓
Load model + Run benchmark tests
  ↓
Validate output format + Check performance
  ↓
Approval gate (manual review)
  ↓
Deploy to staging → Monitor 24h
  ↓
Canary deploy to production → Monitor metrics
  ↓
Full cutover (or rollback if metrics degrade)
```

See [08_WORKFLOW.md](08_WORKFLOW.md) for workflow automation details.

---

## Migrate Historical Services to MaaS

1. **Assess:** current model, API interface, resource requirements, SLAs
2. **Prepare:** register model to Model Repo, document format, test in AIS
3. **Create MaaS service:** select model, configure billing, set resources
4. **Test:** verify API compatibility, load test, compare with legacy
5. **Migrate traffic:** canary deployment (redirect subset) → monitor → increase gradually
6. **Full cutover → Decommission legacy**

---

## Batch Inference

### What it is

Asynchronous processing of large numbers of inference requests. Not real-time — submit a job, check results later.

**Use cases:**
- LLM-as-judge evaluation (score many outputs at once)
- Large-scale dataset classification
- Text embedding / vectorization at scale
- Batch processing of customer data

### Limits
- Max **50,000 requests per file**
- Max **200 MB per file** (split large datasets into multiple files)
- All requests in one file must use the **same model** (can override per-request in body)
- Results expire after configured duration

### Batch File Format (JSONL)

```jsonl
{"custom_id": "req-001", "method": "POST", "url": "/v1/chat/completions", "body": {"model": "compass-max", "messages": [{"role": "system", "content": "You are helpful."}, {"role": "user", "content": "Classify: positive or negative? 'I love this product'"}]}}
{"custom_id": "req-002", "method": "POST", "url": "/v1/chat/completions", "body": {"model": "compass-max", "messages": [{"role": "system", "content": "You are helpful."}, {"role": "user", "content": "Classify: positive or negative? 'Terrible experience'"}]}}
```

**Required field:** `custom_id` — uniquely identifies each request for result matching.

### Creating a Batch Job (UI)

**Navigation:** MAAS / Model Deployment / Batch Inference → **+New Batch Inference**

| Field | Description |
|---|---|
| Name | Job identifier |
| Description | Purpose/notes |
| Input File | JSONL file (local upload) |
| Model | Select deployed running service |
| Completion Window | Max runtime (default: 24h) |
| Output Expiration | How long to keep results |
| Endpoint | API endpoint for all requests |

### Job Status Flow

```
Pending → Validating → In Progress → Finalizing → Completed
                            ↓
                         Expired (if exceeds completion window)
                   Failed (upload or validation error)
```

| Status | Description |
|---|---|
| Pending | Creating job |
| Validating | Uploading / validating file |
| Failed | Upload or validation failed |
| In Progress | Processing requests |
| Finalizing | Preparing results |
| Completed | All requests done |
| Expired | Exceeded completion window |

### Result Files

When Completed, download two files:
- **Result file:** Successful responses with `custom_id` matching
- **Error file (optional):** Failed requests with error details

```jsonl
{"id":"75_req-001","custom_id":"req-001","response":{"status_code":200,"body":{"choices":[{"message":{"content":"positive"}}],"usage":{"prompt_tokens":30,"completion_tokens":5}},"error":null}}
{"id":"75_req-002","custom_id":"req-002","response":{"status_code":200,"body":{"choices":[{"message":{"content":"negative"}}]},"error":null}}
```

### Programmatic Batch API (Python)

```python
from openai import OpenAI
import time

api_key = "<your-ais-api-key>"
api_base = "https://ais.mlp.shopee.io/api/batch-inference-api/v1"

client = OpenAI(api_key=api_key, base_url=api_base)

# Step 1: Upload batch file
with open("batch_requests.jsonl", "rb") as f:
    file_response = client.files.create(file=f, purpose="batch")
file_id = file_response.id

# Step 2: Create batch job
batch = client.batches.create(
    input_file_id=file_id,
    endpoint="/v1/chat/completions",
    completion_window="24h"
)

# Step 3: Poll for completion
while True:
    batch = client.batches.retrieve(batch.id)
    print(f"Status: {batch.status}")
    if batch.status in ("completed", "failed", "expired"):
        break
    time.sleep(30)

# Step 4: Retrieve results
if batch.status == "completed":
    results = client.batches.retrieve_results(batch.id)
    # Process results...
```

### RayBatch SDK

For distributed batch processing with Ray:
- Scales to thousands of parallel requests
- More efficient than sequential processing
- Use when a single batch job is not sufficient

---

## Key Limitations

- **MaaS is whitelist-only:** Contact kexin.wu@shopee.com for access
- **DeepSeek-R1 671B:** Requires special approval (Changsu.Liao@shopee.com)
- **Protocol:** HTTP only (currently — no gRPC)
- **Batch inference:** Async only, not real-time; max 50K/200MB per file
- **Cross-zone:** Service must run in same zone as data
- **P0/P1 services:** Require backed-up models
