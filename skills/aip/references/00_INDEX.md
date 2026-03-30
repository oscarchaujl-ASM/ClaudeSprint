# Shopee AI Platform (AIP / AIS) — Knowledge Base Index

**Platform full name:** Shopee Machine Learning Platform / Shopee AI Studio (AIS)
**Last synthesised:** 2026-03-27 (source: 119 official docs in raw-kb/ai_platform/)
**Raw reference:** `main-kb/domain/shopee_ai_platform_full_reference.md` (2,571 lines)

---

## Quick Entry Points

| Question | Go to |
|---|---|
| What is AIP/AIS? URLs? Architecture? | [01_OVERVIEW.md](01_OVERVIEW.md) |
| Notebook, JupyterLab, VSCode, SPFS, env vars | [02_AIS_ENVIRONMENT.md](02_AIS_ENVIRONMENT.md) |
| Processing Job (ETL, batch compute) | [02_AIS_ENVIRONMENT.md](02_AIS_ENVIRONMENT.md) |
| Training Experiments (single/distributed) | [02_AIS_ENVIRONMENT.md](02_AIS_ENVIRONMENT.md) |
| Dataset upload, SDK, AI-Tag, LLM dataset format | [03_DATASET.md](03_DATASET.md) |
| Model Repo, versioning, backup, CLI | [04_MODEL_REPO.md](04_MODEL_REPO.md) |
| CompassLLMs, SFT tuning, GRPO, large models | [05_LLM.md](05_LLM.md) |
| Online inference service (MaaS), TU vs TPM billing | [06_MAAS.md](06_MAAS.md) |
| Batch inference (JSONL, 50K requests) | [06_MAAS.md](06_MAAS.md) |
| Model evaluation (benchmarks, effectiveness, efficiency) | [07_EVALUATION.md](07_EVALUATION.md) |
| Workflow automation, cron triggers, DAGs, CI/CD | [08_WORKFLOW.md](08_WORKFLOW.md) |
| HDFS/DI integration, ImageHub, SPFS, GPU quota | [09_INFRASTRUCTURE.md](09_INFRASTRUCTURE.md) |
| What AIP cannot do / access-restricted features | [10_LIMITATIONS.md](10_LIMITATIONS.md) |
| CLI commands, SDK imports, API endpoints, env vars | [11_API_REFERENCE.md](11_API_REFERENCE.md) |
| Glossary of all AIP/AIS terms | [01_OVERVIEW.md#glossary](01_OVERVIEW.md) |

---

## Sub-MD Files

```
skills/aip/
├── 00_INDEX.md                ← This file
├── 01_OVERVIEW.md             ← Platform identity, architecture, key users, glossary
├── 02_AIS_ENVIRONMENT.md      ← Notebook + Processing Job + Training Experiment
├── 03_DATASET.md              ← Dataset management, upload, SDK, AI-Tag
├── 04_MODEL_REPO.md           ← Model versioning, CLI, formats, backup
├── 05_LLM.md                  ← CompassLLMs, LLM tuning (SFT/GRPO), large model ops
├── 06_MAAS.md                 ← MaaS online serving + Batch inference + billing
├── 07_EVALUATION.md           ← Effectiveness, efficiency, benchmarks, metric tasks
├── 08_WORKFLOW.md             ← Workflow DAGs, cron/webhook/DI triggers, CI/CD
├── 09_INFRASTRUCTURE.md       ← HDFS/DI, ImageHub/Harbor, SPFS, GPU/TPM quota
├── 10_LIMITATIONS.md          ← Constraints, access-restricted features, deprecated items
└── 11_API_REFERENCE.md        ← All CLI commands, SDK imports, API endpoints, env vars
```

---

## Key Abbreviations (Quick Cheatsheet)

| Term | Meaning |
|---|---|
| AIS | AI Studio — Shopee's unified ML platform |
| AIP | AI Platform — used interchangeably with AIS |
| MaaS / MAAS | Model as a Service (online inference module) |
| TU | Token Unit — normalized token consumption (postpaid) |
| TPM | Token Units Per Minute — prepaid quota |
| SPFS | Shopee Parallel FileSystem |
| DI | DataSuite — Shopee's data/ETL platform |
| CompassLLM | Shopee's proprietary large language model |
| SFT | Supervised Fine-Tuning |
| GRPO | Group Relative Policy Optimization (RLHF variant) |
| MLLM | Multimodal Large Language Model |
| HPA | Horizontal Pod Autoscaling |
| SPBS | Shopee Platform Block Storage (temporary) |
| USS | Unified Storage System |

---

## Platform URLs

| Environment | URL |
|---|---|
| Live | https://ais.mlp.shopee.io/projects/list |
| Non-live | https://ais.mlp.test-stable.shopee.io/projects/list |
| Compass LLMs | https://compass.llm.shopee.io/ |
| Batch Inference API | https://ais.mlp.shopee.io/api/batch-inference-api/v1 |
