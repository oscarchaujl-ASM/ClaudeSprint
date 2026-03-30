# AIP/AIS — Platform Overview & Glossary

## What is AIP / AIS?

**Shopee AI Studio (AIS)** — also called **AI Platform (AIP)** — is Shopee's official, unified ML platform. It covers the entire machine learning lifecycle: data preparation, model training, experiment tracking, model deployment, and pipeline automation.

- **Built on:** Kubernetes (k8s), cloud-native, multi-zone
- **Live URL:** https://ais.mlp.shopee.io/projects/list
- **Non-live URL:** https://ais.mlp.test-stable.shopee.io/projects/list
- **Compass LLMs (LLM API):** https://compass.llm.shopee.io/

---

## Core Architecture — 10 Subsystems

| # | Module | What it does |
|---|---|---|
| 1 | **Dataset Management** | Store, version, label, and serve datasets at any scale |
| 2 | **Notebook** | JupyterLab / VSCode interactive development environment |
| 3 | **Processing Job** | Containerized ETL / batch compute tasks (optional Ray) |
| 4 | **Experiment** | Run and track ML training jobs (single or distributed) |
| 5 | **Model Repository** | Centralized model versioning and lifecycle management |
| 6 | **MaaS (Online Service)** | Deploy models as HTTP APIs with TU/TPM billing |
| 7 | **Batch Inference** | Async JSONL batch processing (up to 50K requests/job) |
| 8 | **Evaluation** | Effectiveness, efficiency, and benchmark model evaluation |
| 9 | **Workflow** | DAG-based automation: cron, webhook, or DI-triggered |
| 10 | **Infrastructure** | SPFS, HDFS/DI, ImageHub, GPU virtualization, quota management |

---

## Integration with Shopee Ecosystem

| Shopee System | How AIS connects |
|---|---|
| **DataSuite (DI)** | Read/write HDFS tables; DI markers can trigger AIS workflows |
| **Harbor / ImageHub** | Container image registry for training and service images |
| **Shopee Log Platform** | Centralized logging for Notebook and job stdout/stderr |
| **Grafana** | Resource usage and service monitoring dashboards |
| **Seatalk** | Real-time alerts via AIS Robot for job status changes |
| **SPFS** | Shopee Parallel Filesystem for high-throughput I/O |
| **S3 / USS** | Object storage (requires Data Infra approval) |

---

## Who Uses AIP

| Role | Primary AIP usage |
|---|---|
| **ML Algorithm Researcher** | Notebooks, large-scale distributed training, LLM fine-tuning |
| **ML Engineer** | Experiment management, model deployment, service CI/CD |
| **Data Engineer** | Dataset prep, HDFS pipelines, Processing Jobs |
| **Project Admin** | Resource allocation, quota, cost management |
| **Tenant Admin** | Global settings, user roles, billing governance |

> **SPX Last Mile Analyst (Matheus):** Most relevant modules are **Batch Inference** (LLM bulk scoring), **MaaS** (calling deployed LLM services), **Workflow** (automated pipelines), and **Processing Job** (custom batch compute).

---

## Organization Model

```
Tenant (top-level org unit)
└── Project(s) (resource containers)
    ├── Members (roles: admin / member / viewer)
    ├── Datasets
    ├── Experiments / Notebooks / Processing Jobs
    ├── Model Repos
    └── Online Services
```

- Resources (GPU, storage, TPM quota) are allocated per project
- Users belong to projects; project admins control auto-kill timeouts and billing
- API Keys are scoped per project (max 2 per project)

---

## Key Billing Concepts

**TU (Token Unit)** — postpaid, pay-as-you-go
- 1 TU = normalized token consumption adjusted by model's complexity coefficient
- Formula: `tokens ÷ normalization_factor = TUs`
- Default for experiments and POCs; possible request queuing under load

**TPM (Token Units Per Minute)** — prepaid, reserved quota
- Pre-allocate guaranteed capacity; no queuing; SLA-grade latency
- Requires budget approval → tenant admin allocates to projects
- Formula: `TPM = TUs consumed in that minute`
- To apply: see [09_INFRASTRUCTURE.md — TPM Quota](09_INFRASTRUCTURE.md)

**Normalization Coefficient** — reflects model computational complexity
- Input and output have separate coefficients
- Example: 2,000 input tokens ÷ factor 2.0 = 1,000 TU input; 1,000 output tokens ÷ factor 0.5 = 2,000 TU output → total 3,000 TU

---

## Glossary

### Platform & Core Terms

| Term | Definition |
|---|---|
| **AIS** | AI Studio — Shopee's main ML development platform |
| **AIP** | AI Platform — used interchangeably with AIS |
| **MaaS / MAAS** | Model as a Service — online inference serving module |
| **Experiment** | Algorithmic strategy; contains multiple training runs |
| **Run** | Single training trial; has logs, metrics, and artifacts |
| **Zone** | Separate datacenter; no cross-zone connectivity |
| **Artifact** | Dataset or model file managed by the platform |
| **Notebook** | Interactive IDE (JupyterLab or VSCode) |
| **Tenant** | Top-level organization unit in AIS |
| **Project** | Resource container within a tenant |

### Dataset Terms

| Term | Definition |
|---|---|
| **AIS Dataset Format** | Platform-standard dataset spec enabling visualization/analysis |
| **Separated-Storage** | Large dataset architecture: annotations mounted, media via SDK |
| **Data Access** | Config for reading from HDFS, S3, or USS |
| **AI-Tag** | Labeling system for dataset annotation |

### Training Terms

| Term | Definition |
|---|---|
| **Processing Job** | Containerized data task (ETL, batch compute; optional Ray) |
| **Distributed Training** | Multi-pod coordinated training (PyTorch supported) |
| **Entry Point** | Bash command to execute — must be absolute path |
| **Resource Package** | Pre-defined CPU/GPU/memory/storage combo |
| **Waiting Queue** | FIFO queue for jobs awaiting resource allocation |
| **TensorBoard** | Metric visualization tool (put .events files in /home/work/tensorboard/) |

### LLM Terms

| Term | Definition |
|---|---|
| **CompassLLM** | Shopee's proprietary large language model (v1.3.0 as of 2024-12) |
| **CompassMLLM** | Multimodal variant (v0.2.0 as of 2024-11) |
| **SFT** | Supervised Fine-Tuning — instruction-following training |
| **GRPO** | Group Relative Policy Optimization — RLHF alternative |
| **RLHF** | Reinforcement Learning from Human Feedback |
| **Reward Function** | Custom scoring function driving GRPO training |
| **Quantization** | Reduce model precision (int4 / int8 / fp8) for size/speed |

### Service Terms

| Term | Definition |
|---|---|
| **TU** | Token Unit — normalized token consumption (postpaid billing) |
| **TPM** | Token Units Per Minute — prepaid quota |
| **Normalization Coefficient** | Adjusts token count for relative model complexity |
| **Online Service** | Deployed model exposed as HTTP API |
| **Batch Inference** | Async processing of up to 50K inference requests per job |
| **HPA** | Horizontal Pod Autoscaling |

### Infrastructure Terms

| Term | Definition |
|---|---|
| **SPFS** | Shopee Parallel FileSystem (high-performance distributed storage) |
| **HDFS** | Hadoop Distributed File System |
| **DI / DataSuite** | Shopee's data warehouse / ETL platform |
| **ImageHub** | Docker container image registry (Harbor-based) |
| **SPBS** | Shopee Platform Block Storage — temporary, deleted after job |
| **S3** | Object storage from Data Infra (requires access approval) |
| **Sidecar** | Supporting container (e.g., for SPFS mounting) |
| **Pod** | Kubernetes container execution unit |

### Workflow Terms

| Term | Definition |
|---|---|
| **Workflow** | DAG of steps for pipeline automation |
| **DAG** | Directed Acyclic Graph — steps ordered with no cycles |
| **Trigger** | What starts a workflow: cron, webhook, manual, or DI marker |
| **Backfill** | Re-run a workflow for past time periods (DI-triggered only) |
| **DI Marker** | Output indicator from DI tasks triggering downstream AIS workflows |
| **Cron Expression** | Schedule format — e.g., `"0 1 * * *"` = 1 AM daily |

### Evaluation Terms

| Term | Definition |
|---|---|
| **Effectiveness** | Model correctness / quality metrics |
| **Efficiency** | Throughput, latency, GPU memory |
| **Benchmark** | Standard test suite (GSM8K, HumanEval, MMLU, etc.) |
| **LLM-as-Judge** | Using an LLM to evaluate another model's outputs |
| **Metric Task** | Custom metric collection during training or inference |

### Storage Terms

| Term | Definition |
|---|---|
| **Filesystem** | Persistent storage mounted at /home/work in containers |
| **SPBS** | Shopee Platform Block Storage — temporary only |
| **Mount Path** | Path where storage appears inside the container |
| **Parquet** | Recommended columnar data format for HDFS/AIS |
