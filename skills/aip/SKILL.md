---
name: aip
description: "Shopee AI Platform (AIP/AIS) skill — CompassLLMs, MaaS online serving, batch scoring, training experiments, workflow automation, and infrastructure. Use when the user asks about or wants to use AIP, AIS, CompassLLM fine-tuning, batch scoring at scale, ML pipeline automation, HDFS processing, or any AIS/AIP/MaaS capability. Triggers on: AIP, AIS, MaaS, fine-tune, SFT, GRPO, training experiment, online service, batch scoring, ML pipeline, HDFS, workflow DAG, AIS notebook."
---

# AIP Skill — Shopee AI Platform

## When to use this skill

Invoke this skill when Matheus asks about or wants to use:
- **CompassLLMs** — calling, fine-tuning, deploying Shopee's internal LLMs
- **Batch scoring / bulk LLM inference** — scoring parcels, classifying text, embedding at scale
- **Online service invocation** — calling a deployed AIS model API
- **Training or fine-tuning models** — SFT, GRPO, PyTorch experiments
- **ML pipeline automation** — scheduled retraining, CI/CD for models
- **HDFS data processing jobs** — ETL batch tasks within AIS
- **Anything involving AIS / AIP / MaaS / CompassLLM**

---

## Quick-Access Sub-MDs

```
skills/aip/
├── references/
│   ├── 00_INDEX.md           ← Master index + all quick-entry URLs
│   ├── 01_OVERVIEW.md        ← Platform architecture, who uses it, billing concepts, full glossary
│   ├── 02_AIS_ENVIRONMENT.md ← Notebook, Processing Job, Training Experiment
│   ├── 03_DATASET.md         ← Dataset upload, SDK, AI-Tag, LLM dataset format
│   ├── 04_MODEL_REPO.md      ← Model versioning, CLI, backup, ImageHub
│   ├── 05_LLM.md             ← CompassLLMs, SFT/GRPO tuning, optimization, evaluation
│   ├── 06_MAAS.md            ← Online serving, TU/TPM billing, Batch Inference API
│   ├── 07_EVALUATION.md      ← Effectiveness, efficiency, benchmarks, metric tasks
│   ├── 08_WORKFLOW.md        ← DAG automation, cron/webhook/DI triggers, CI/CD
│   ├── 09_INFRASTRUCTURE.md  ← HDFS/DI, ImageHub, SPFS, GPU quota, TPM application
│   ├── 10_LIMITATIONS.md     ← What cannot be done, access-restricted features
│   └── 11_API_REFERENCE.md   ← All CLI, SDK, API endpoints, env vars in one place
```

---

## Routing Guide

```
Matheus wants to...
│
├── Call an LLM service (online, real-time)
│   └── → references/06_MAAS.md (Service Invocation)
│
├── Score / classify thousands of rows with an LLM
│   └── → references/06_MAAS.md (Batch Inference section)
│
├── Fine-tune CompassLLM on Shopee data
│   └── → references/05_LLM.md (SFT or GRPO)
│       └── → references/02_AIS_ENVIRONMENT.md (Training Experiment)
│
├── Deploy a model as an API
│   └── → references/06_MAAS.md (Create Online Service)
│       └── → references/04_MODEL_REPO.md (register model first)
│
├── Run a batch ETL / data processing job
│   └── → references/02_AIS_ENVIRONMENT.md (Processing Job)
│       └── → references/09_INFRASTRUCTURE.md (HDFS integration)
│
├── Automate a periodic pipeline (retraining, scoring)
│   └── → references/08_WORKFLOW.md
│
├── Evaluate a model (quality, speed, benchmarks)
│   └── → references/07_EVALUATION.md
│
├── Manage datasets or run labeling
│   └── → references/03_DATASET.md
│
├── Upload or download a model
│   └── → references/04_MODEL_REPO.md (CLI section)
│       └── → references/11_API_REFERENCE.md (CLI commands)
│
├── Ask what AIP cannot do / who to contact for access
│   └── → references/10_LIMITATIONS.md
│
└── Need CLI commands / API endpoints / SDK code
    └── → references/11_API_REFERENCE.md
```

---

## Key Facts (Memorize These)

| Fact | Value |
|---|---|
| Platform name | Shopee AI Studio (AIS) / AI Platform (AIP) |
| Live URL | https://ais.mlp.shopee.io/projects/list |
| Proprietary LLM | CompassLLM v1.3.0 (LLM), CompassMLLM v0.2.0 (multimodal) |
| MaaS access | Whitelist only — contact kexin.wu@shopee.com |
| DeepSeek-R1 671B | Special contact needed — Changsu.Liao@shopee.com |
| Batch inference limit | 50,000 requests / 200 MB per file |
| Billing: TU | Postpaid, pay-per-use, possible queuing |
| Billing: TPM | Prepaid, guaranteed low-latency, requires budget approval |
| Notebook kernel reset | Every 2 weeks — always save to /home/work/ filesystem |
| SPFS minimum resource | 2c16g (2 CPU / 16 GB RAM) for sidecar |
| Large dataset threshold | ≥ 20M files OR ≥ 4TB → separated-storage mode |
| API Keys | Max 2 per project |
| Internal PyPI | https://pypi.garenanow.com/simple/ |

---

## Most Relevant for SPX Last Mile Analyst

As a **data analyst** (not ML engineer), Matheus's most likely AIP use cases are:

1. **Batch LLM scoring** — classify/summarize many rows of parcel/ops data
   → `references/06_MAAS.md` Batch Inference section

2. **Call a deployed LLM service** — use CompassLLM as an AI assistant in a pipeline
   → `references/06_MAAS.md` Service Invocation + `references/11_API_REFERENCE.md`

3. **Processing Job** — run a batch Python script on HDFS data at scale
   → `references/02_AIS_ENVIRONMENT.md` Processing Job

4. **Understand what's available** — what models are deployed, what can be called
   → `references/05_LLM.md` + `references/01_OVERVIEW.md`

5. **Build an automated pipeline** — trigger model scoring when new data lands in DI
   → `references/08_WORKFLOW.md` (DI-triggered workflows)

---

## Source

- **Synthesised from:** 119 official AIS/AIP documentation files
- **Raw source archive:** `raw-kb/archive/ai_platform_processed_20260327/`
- **Full reference doc:** `main-kb/domain/shopee_ai_platform_full_reference.md`
- **Synthesis date:** 2026-03-27
