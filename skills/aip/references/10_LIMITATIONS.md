# AIP/AIS — Limitations, Constraints & Access-Restricted Features

Use this file to understand what AIP cannot or should not do, and what requires special approval.

---

## Feature Maturity Status

### Fully Functional (Production-Ready)

- Dataset upload, versioning, incremental upload
- Notebook development environment (JupyterLab + VSCode)
- Training Experiments (single-instance and distributed)
- Model Repository
- Online Service deployment (CompassLLMs + registered models)
- Processing Jobs
- Basic workflow automation
- Batch Inference

### Under Construction (Partial / Unstable)

- **Dataset visualization** — UI for data exploration
- **Advanced data analysis tools** — statistical profiling
- **Complete batch inference status tracking UI** — limited progress visibility
- **Enhanced real-time collaboration** — simultaneous editing features

### In Planning Stage (Not Yet Available)

- **Dataset mining** — auto-generate new datasets from existing
- **Advanced ML-based data quality assessment**
- **Automatic model optimization suggestions**
- **Metric Task CLI** — documented as "coming soon"

---

## Access-Restricted Features (Contact Required)

| Feature | Contact | Reason |
|---|---|---|
| **MaaS access** | kexin.wu@shopee.com | Early access / whitelist only |
| **DeepSeek-R1 (671B) deployment** | Changsu.Liao@shopee.com | Very high compute requirements |
| **SPFS Storage quota** | jeck.huang@shopee.com | Quota management |
| **TPM Quota allocation** | Tenant admin + budget approval | Governance process |

---

## Zone & Region Constraints

- Zones = **separate datacenters with no connectivity**
- Cannot share resources across zones
- Cannot move running jobs between zones
- Must choose zone at creation time; cannot change later
- Not all services available in all regions

---

## Model Constraints (for MaaS Deployment)

A model can only be deployed as an online service if:
- Upload Status = **Checked** (not just "uploaded")
- Availability Status = **Ready** (processed and verified)
- Commercial Use Approval ≠ **Disapproved** (HF models require license review)

For **P0 / P1 production services**: model must have **backup enabled** in Model Repo.

---

## Notebook Constraints

| Constraint | Detail |
|---|---|
| **Kernel auto-shutdown** | Every 2 weeks — all kernel state lost |
| **Unsaved work** | Lost if not saved to filesystem |
| **SPFS sidecar OOM** | Minimum 2c16g recommended for SPFS in Notebook |
| **VSCode + SPFS** | "Transport endpoint" errors = sidecar crashed; enable Watcher Exclude Files |
| **Package persistence** | Packages installed in Notebook reset on kernel shutdown |

**Best practice:** Save everything to `/home/work/` filesystem, not kernel memory.

---

## Performance & Scale Constraints

### Large Model Training

- Distributed training on 100+ GPUs can have coordination overhead
- Communication bandwidth can become a bottleneck
- Gradient synchronization introduces latency
- User must implement distributed training logic — **no auto-parallelization**

### Large Dataset Processing

- Datasets > 20M files require separated-storage mode (no direct mount)
- SDK-based media access is slower than direct filesystem mount
- Single directory limit: ~700K files before scan degrades

### Batch Inference

- Max **50,000 requests per file**
- Max **200 MB per file**
- Asynchronous only — not real-time
- Results expire after configured duration

---

## Storage Constraints

| Storage Type | Constraint |
|---|---|
| **SPBS** | Temporary only — deleted after job completion |
| **S3** | Requires prior Data Infra team approval |
| **HDFS** | Hadoop V2 compatible only |
| **Model Backup** | Consumes storage quota; not free |
| **Read-only vs write-only mounts** | Separate configurations required |

---

## Integration Constraints

### DataSuite (DI)

- Output DI markers must be **manually generated in code**
- Auto-generated markers from DI are not AIS-workflow-compatible
- Workflow backfill only works for **DI-triggered workflows**
- Cron-triggered workflows have no backfill UI — manual re-run only

### Git (Code Source)

- Internal repositories only: `git.garena.com`
- Requires access token for authentication
- HTTP clone with proxy

### ImageHub / Harbor

- Image signing required for production services
- Build time: ~5–10 minutes
- First image pull may be slow

---

## Workflow Limitations

- No parallel execution of independent steps (sequential DAG only)
- Limited conditional logic (basic if/then)
- Variables are per-execution scope — not persisted across runs
- Variables must be explicitly passed between steps
- No loop constructs in workflows

---

## API & SDK Limitations

- **API Keys:** Max 2 per project; project-scoped only
- **Protocol:** HTTP only (no gRPC currently)
- **Batch Inference SDK:** OpenAI-compatible API only
- **CLI `modelrepo`:** Deprecated — use `ais model` commands

---

## Deprecated Features

| Deprecated | Replacement |
|---|---|
| `modelrepo` CLI | `ais model upload/download/sync` commands |
| Old model upload syntax | Current `ais model upload` syntax |

---

## Less-Documented / Unknown Areas

(As of documentation synthesis date 2026-03-27)

- Advanced workflow features (dynamic step generation)
- Kubernetes event debugging in depth
- Custom image build optimization strategies
- Full security / access control model details
- Cost estimation tooling details
- Full audit log structure
