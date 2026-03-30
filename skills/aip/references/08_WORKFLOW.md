# Workflow & Automation

Covers AIS Workflow module: DAG-based automation, triggers, periodic pipelines, CI/CD, backfill, and DI integration.

---

## Workflow Module Overview

**Purpose:** Automate ML pipelines using DAG (Directed Acyclic Graph) execution.

**Use cases:**
- Periodic model retraining on new data
- Scheduled data processing (ETL)
- Automated CI/CD for model deployment
- Complex multi-step ML pipelines
- Event-driven pipelines (data arrival, webhook events)

---

## Core Concepts

| Concept | Definition |
|---|---|
| **Workflow** | DAG of steps; the full automation pipeline |
| **Step** | Individual task (Processing Job, HTTP call, Experiment, etc.) |
| **Trigger** | What starts the workflow |
| **Variables** | Data passed between steps |
| **Backfill** | Re-run past time periods |

---

## Trigger Types

| Trigger | When it fires |
|---|---|
| **Cron** | On a schedule (standard cron expression) |
| **Manual** | On-demand button click or API call |
| **Webhook** | When external HTTP event is received |
| **DataSuite (DI)** | When upstream DI data task completes (via DI Marker) |

---

## Cron Triggers

**Cron expression examples:**

```
"0 1 * * *"    → every day at 1:00 AM
"0 */6 * * *"  → every 6 hours
"0 0 * * 1"    → every Monday at midnight
"30 8 * * 1-5" → weekdays at 8:30 AM
```

**Periodic Data Processing example:**
```
Cron Trigger (daily 1 AM)
  ↓
Fetch data from DI Hive (HDFS parquet)
  ↓
Processing Job: transform + clean
  ↓
Write results back to HDFS
  ↓
Optional: trigger downstream analysis
```

---

## Webhook Trigger

**Event-driven workflows:**

```bash
# Trigger workflow via HTTP
curl -X POST https://ais.mlp.shopee.io/webhook/{WORKFLOW_ID} \
  -H "Content-Type: application/json" \
  -d '{"model_id": "123", "version": "v2", "event": "new_model_registered"}'
```

**Configuration:**
1. Create webhook endpoint in workflow definition
2. Receive events at unique URL
3. Parse event payload
4. Pass data to workflow steps

**Use cases:** model deployment trigger, data arrival notification, custom event handling.

---

## DI-Triggered Workflows

**Integration with DataSuite (DI):**
- Create **DI Marker** in upstream DI task output
- AIS workflow subscribes to that marker
- When DI task completes and writes marker, AIS workflow auto-triggers

**Naming note:** AIS HTTP tasks are prefixed with `"aiswf_"` in DI.

**Output markers:** Must be **manually generated** in your code — auto-generated DI markers are not compatible.

---

## Workflow Step Parameters

| Parameter | Type | Description |
|---|---|---|
| `timeout` | Duration | Max execution time for this step |
| `retry` | Integer | Retry count on failure |
| `backoff` | Duration | Delay between retries |
| `condition` | Boolean | Execute step only if condition is true |
| `parallel` | Integer | Run N parallel instances |

---

## Workflow Variables (Data Flow)

Variables pass data between steps:

```
Step 1: Data Validation
  → Output: record_count = 1,500,000

Step 2: Model Training
  → Input: record_count (used to set batch size)
  → Output: model_version = "v2026-03-27"

Step 3: Conditional Deploy
  → Input: model_version
  → Condition: eval_score > 0.90
  → Output: service_url
```

**Variable types:** String, Integer, Float, Boolean, List, JSON object, File paths, Model IDs

**Scope:** Variables are scoped per workflow execution. Not persisted across executions. Must explicitly pass between steps.

---

## Periodic Model Training + Deployment

**Full ML pipeline example:**

```
Trigger (Cron or DI)
  ↓
[Step 1] Data Processing Job
  ↓ (clean, transform, feature engineering)
[Step 2] Training Experiment
  ↓ (train new model version)
[Step 3] Model Evaluation
  ↓ (run benchmark)
[Step 4] Conditional Branch
  ├── Quality ✓ (score > threshold)
  │     ↓
  │   [Step 5a] Deploy to Staging → Monitor 24h
  │     ↓
  │   [Step 5b] Canary to Production → Ramp up
  │
  └── Quality ✗ (score ≤ threshold)
        ↓
      Alert (Seatalk) + Stop workflow
```

---

## Service CI/CD via Workflow

**Automated deployment pipeline:**

1. **Test Stage:** load model → benchmark → validate output format → check metrics
2. **Approval Gate:** manual review → performance comparison → risk assessment
3. **Staging Deploy:** deploy to staging → smoke tests → 24h monitoring
4. **Production Deploy:** canary rollout → monitor → full cutover
5. **Automated Rollback:** if error rate or latency degrades

---

## Workflow Backfill

**Re-running past time periods after a bug fix or data issue:**

### From DI Platform (Recommended)
1. Find upstream DI task
2. Click **Backfill** button
3. Configure time range
4. Cascade triggers downstream AIS workflows for each period

### From AIS
- Only works for **DI-triggered workflows**
- Manual re-run for cron-only workflows (no built-in backfill UI for cron)

**Limitation:** Backfill is currently only supported for DI-triggered workflows.

---

## Template Center

Reusable templates for common workflow patterns:

**Processing Job Templates:**
- Standard ETL patterns
- Data cleaning recipes
- Aggregation templates

**Experiment Templates:**
- Standard training configurations
- Distributed training setups

**Workflow Templates:**
- Periodic retraining workflow
- Data pipeline workflow
- Service deployment CI/CD workflow

**Usage:** Select template → customize parameters → launch with one click.

---

## Current Limitations

| Limitation | Detail |
|---|---|
| **No true parallel DAG** | No parallel execution of independent steps currently |
| **Limited conditionals** | Basic if/then only |
| **Backfill** | Only for DI-triggered workflows |
| **Cron re-run** | Manual re-run per period (no backfill UI) |
| **Variable scope** | Per-execution only; not persisted |
| **DI output markers** | Must be manually generated in code |
