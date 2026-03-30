# Model Evaluation

Covers AIS's evaluation framework: effectiveness, efficiency, benchmarks, custom metric tasks.

---

## Evaluation Module Overview

**Purpose:** Assess model quality across multiple dimensions before or after deployment.

**Four evaluation types:**

| Type | What it measures |
|---|---|
| **Effectiveness** | Model correctness and output quality |
| **Efficiency** | Performance: throughput, latency, resource use |
| **Benchmark** | Standard test suites (GSM8K, MMLU, etc.) |
| **Metric Task** | Custom metric collection during training/inference |

---

## Evaluation Task Types

**Standard templates available:**

| Task Type | Examples |
|---|---|
| **Classification** | Sentiment analysis, intent detection, topic classification |
| **Generation** | Translation quality, summarization, open-ended Q&A |
| **Retrieval** | Relevance ranking, document matching |
| **Custom** | User-defined evaluation logic |

---

## Evaluation Metrics

### Automated Metrics (Reference-Based)

| Metric | Use case |
|---|---|
| **BLEU** | Machine translation quality |
| **ROUGE** | Summarization quality |
| **METEOR** | Translation / generation alignment with references |
| **Exact Match** | QA accuracy (requires exact string match) |
| **F1 Score** | Precision + recall balance (token overlap) |
| **Accuracy** | Classification correctness |

### LLM-as-Judge

Use a deployed LLM service (via Batch Inference) to score outputs from another model:

```python
# Pattern: send model output to judge LLM
# Judge returns a score / verdict

judge_prompt = """
Rate the following answer on a scale of 1-5 for correctness and clarity.
Question: {question}
Answer: {model_output}
Return only an integer between 1 and 5.
"""
```

### Custom Metrics

- Define arbitrary evaluation functions in Python
- Domain-specific scoring logic
- Integrate with Experiment Tracking SDK (`aip-metriclog`)

---

## Effectiveness Evaluation

**Human Evaluation:**
- Crowdsourced annotation via AI-Tag
- Structured rating forms
- Quality control (reviewer role)

**Automated Evaluation:**
- Reference-based metrics (BLEU, ROUGE, etc.)
- Reference-free metrics (LLM-as-judge)
- Custom scorers

**Typical workflow:**
1. Select evaluation dataset (held-out test set)
2. Run model inference on test set (use Batch Inference for scale)
3. Score outputs with metrics or LLM judge
4. Compare vs. baseline or previous version
5. Log to Experiment Tracking for comparison

---

## Efficiency Evaluation

Services used for efficiency evaluation must expose **OpenAI-compatible API** (see [06_MAAS.md](06_MAAS.md)).

**Metrics tracked:**
- **Throughput:** tokens/second (input + output)
- **Latency:** p50, p95, p99 response time
- **GPU memory usage:** VRAM consumption
- **Cost per token:** TU consumption per 1K tokens

**Infrastructure:**
- Containerized evaluation logic
- GPU support available
- Distributed evaluation via Ray
- Result aggregation

---

## Benchmark Evaluation

**Standard benchmarks available in AIS:**

| Benchmark | Domain |
|---|---|
| **GSM8K** | Grade school math word problems |
| **HumanEval** | Python code generation |
| **MMLU** | 57-subject language understanding |
| **HellaSwag** | Common sense reasoning |
| **TruthfulQA** | Factual accuracy and truthfulness |

**How to run:**
1. Navigate to **Evaluation** module in AIS
2. Select benchmark
3. Point to your deployed model service
4. Run evaluation
5. Compare results with leaderboard
6. Track improvements across versions over time

---

## Large Model Evaluation (LLM-Specific)

Evaluation dimensions specific to LLMs:
- **Long-context understanding:** 8K, 32K, 128K context window tests
- **Instruction-following:** Does model follow complex multi-step instructions?
- **Reasoning:** Chain-of-thought, multi-step deduction
- **Alignment:** Safety, helpfulness, harmlessness assessment

---

## Metric Task

**Purpose:** Collect and track custom metrics during training or inference.

**Use cases:**
- Track domain-specific business metrics (e.g., precision on logistics entity extraction)
- Monitor metric over time across training runs
- Compare across model versions

**Integration with Experiment Tracking SDK:**
```python
from aip_metriclog import MetricLogger

logger = MetricLogger()

# Log during training
logger.log_metric("train_loss", 0.45, step=100)
logger.log_metric("domain_f1", 0.87, step=100)

# Log evaluation results
logger.log_metric("eval_bleu", 0.62, step=500)
logger.log_metric("eval_exact_match", 0.71, step=500)
```

Metrics appear in the Run's monitoring tab and can be compared across runs.

---

## Evaluation Runtime

- Containerized evaluation jobs (same as Processing Jobs)
- GPU support for large model evaluation
- Distributed evaluation via Ray for massive test sets
- Result files written to configured output path

---

## Key Notes

- For **efficiency evaluation**: MaaS service must expose OpenAI-compatible `/v1/chat/completions`
- For **bulk evaluation** (LLM-as-judge at scale): use Batch Inference module — up to 50K requests per job
- Benchmarks require deployed service; cannot evaluate raw model files directly
- Metric Task feature CLI availability: "coming soon" per docs
