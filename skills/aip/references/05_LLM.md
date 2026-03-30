# Large Language Models (LLMs) — CompassLLMs & Large Model Operations

Covers Shopee's proprietary CompassLLM suite, open-source large model support, SFT/GRPO fine-tuning, optimization, evaluation, and deployment.

---

## CompassLLMs Overview

**Shopee's proprietary large language model suite.**

| Model | Version | Release |
|---|---|---|
| **CompassLLM (LLM)** | v1.3.0 | 2024-12-06 |
| **CompassLLM (LLM)** | v0.0.3 | 2024-09-24 |
| **CompassMLLM (MLLM)** | v0.2.0 | 2024-11-22 |

- **Compass API Platform:** https://compass.llm.shopee.io/
- CompassMLLM = Multimodal variant (supports image + text input)

---

## Supported Open-Source Large Models in AIS

AIS supports deployment and fine-tuning of major open-source models including:
- **Qwen series** (Qwen2, Qwen2.5, etc.)
- **Mistral series**
- **Llama series** (Llama 2, Llama 3, etc.)
- **DeepSeek-R1 (671B)** — requires special access (contact Changsu.Liao@shopee.com)
- Others added over time

---

## Using Large Models in AIS

| Method | Use case |
|---|---|
| **Notebook** | Interactive experimentation, prompt engineering |
| **Training Experiment** | Full fine-tuning (SFT, GRPO) |
| **Processing Job** | Batch inference with custom scripts |
| **MaaS Online Service** | Production serving via API |
| **Batch Inference** | Async bulk inference (up to 50K requests) |

---

## Quick Download for HuggingFace Models

```python
# Step 1: Install huggingface-hub
# pip install huggingface-hub

# Step 2: Login
from huggingface_hub import login
login("<your-hf-token>")  # Get from https://huggingface.co/settings/tokens

# Step 3: Clone repo skeleton (skip large files)
import subprocess
subprocess.run(
    "GIT_LFS_SKIP_SMUDGE=1 git clone https://huggingface.co/<org>/<model> /home/work/hf/",
    shell=True
)

# Step 4: Download large files
from huggingface_hub import hf_hub_download
hf_hub_download(
    repo_id="<org>/<model>",
    filename="model.safetensors",
    cache_dir="/home/work/hf/"
)
```

**Alternative:** Register model directly to Model Repo from HuggingFace source in the web UI (no code needed).

---

## Large Model Tuning Guide

### Fine-Tuning Methods

#### 1. SFT — Supervised Fine-Tuning

**Purpose:** Teach model to follow specific instructions or domain tasks.

**When to use:**
- Adapt model behavior to specific use cases
- Improve quality on specific task types
- Domain-specific language tuning

**Dataset format:** Instruction-response pairs in LLM Dataset Format (see [03_DATASET.md](03_DATASET.md))

**Key hyperparameters:**
- Learning rate: typically 2e-5 to 5e-5
- Batch size: depends on GPU memory
- Epochs: 1–5 (overfitting risk increases after 3)
- Warmup steps: 10–100
- Max sequence length: model-specific

**Workflow:**
1. Prepare instruction-response dataset → AI-Tag format
2. Configure tuning params
3. Launch Experiment with SFT trainer (CompassLLM base)
4. Monitor loss / perplexity
5. Evaluate on held-out examples
6. Register to Model Repo → Deploy as service

#### 2. GRPO — Group Relative Policy Optimization

**Purpose:** Alignment training without a separate reward model. RLHF alternative.

**Advantages over standard RLHF:**
- Avoids training a separate reward model
- Direct optimization via group-level comparison
- Better sample efficiency
- Simpler pipeline

**Requires:** Reward Function definition (see below)

**Workflow:**
1. Define Reward Function (automated metric, rule-based, or learned)
2. Configure GRPO training: base MLLM, instruction dataset, reward function, group size
3. Launch Experiment with GRPO trainer
4. Per step: generate N responses → score with reward function → train with ranking loss → repeat
5. Evaluate → Register to Model Repo → Deploy

**Group size:** Number of responses generated per prompt for comparison (higher = more stable training signal, higher cost)

### Reward Function

```python
# Example: Rule-based reward function
def reward_function(prompt: str, response: str) -> float:
    # Returns float between 0.0 and 1.0
    score = 0.0
    if len(response) > 10:
        score += 0.3
    if "answer" in response.lower():
        score += 0.5
    # ... domain-specific scoring
    return score
```

**Types:**
- **Automated metrics:** BLEU, ROUGE, exact match
- **Rule-based:** Domain-specific logic
- **Learned reward model:** Separate model trained on human preferences

---

## Large Model Optimization

**Purpose:** Reduce model size/latency for deployment.

| Technique | Method | Effect |
|---|---|---|
| **Quantization** | int8 / int4 / fp8 | Smaller size, faster inference, minor quality tradeoff |
| **KV-cache optimization** | Cache attention keys/values | Faster generation for long conversations |
| **Token pruning** | Remove less important tokens | Reduced computation |
| **Attention optimization** | Flash attention, grouped-query attention | Speed + memory |
| **Speculative decoding** | Draft model + verification | Higher throughput |

---

## Large Model Evaluation

### Effectiveness Evaluation
- **Human evaluation:** Structured feedback from annotators
- **Automated (reference-based):** BLEU, ROUGE, METEOR, Exact Match
- **LLM-as-judge:** Use a deployed LLM to score outputs (requires Batch Inference)

### Efficiency Evaluation
- **Throughput:** tokens/second
- **Latency:** p50/p95/p99 response time
- **GPU memory usage**
- **Cost per token (TU)**

Services used for efficiency evaluation must expose OpenAI-compatible API (see [06_MAAS.md](06_MAAS.md))

### Benchmark Evaluation
Standard benchmarks available in AIS evaluation module:

| Benchmark | What it tests |
|---|---|
| **GSM8K** | Math word problems |
| **HumanEval** | Code generation |
| **MMLU** | Multitask language understanding |
| **HellaSwag** | Common sense reasoning |
| **TruthfulQA** | Factual accuracy |

**Usage:**
1. Select benchmark in Evaluation module
2. Run evaluation against deployed service or model
3. Compare with leaderboard results
4. Track improvements across versions

---

## Deploy CompassLLMs as Online Services

**4-step process:**

1. **Select model:** choose from pre-deployed CompassLLMs
2. **Configure service:** name, billing method (TU or TPM)
3. **Deploy:** platform handles all infrastructure
4. **Call:** via generate or OpenAI-compatible interface

```bash
# Generate interface
curl -X POST http://sg10.aip.mlp.shopee.io/services/107032/generate \
  -H "Content-Type: application/json" \
  -d '{"data": {"question": "What is your name"}}'

# OpenAI-compatible interface
curl -X POST http://sg10.aip.mlp.shopee.io/services/107032/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "compass-max",
    "messages": [{"role": "user", "content": "What is your name?"}]
  }'
```

See full MaaS details in [06_MAAS.md](06_MAAS.md).

---

## Key Limitations

- **DeepSeek-R1 (671B):** Quota-limited, requires special contact with Changsu.Liao@shopee.com
- **Commercial use:** Models from HuggingFace require license verification before deployment
- **GRPO:** User must implement reward function themselves
- **Distributed training:** User must implement PyTorch distributed training logic; no auto-parallelization
