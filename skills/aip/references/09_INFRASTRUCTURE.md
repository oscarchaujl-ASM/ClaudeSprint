# Infrastructure & Operations

Covers HDFS/DI integration, ImageHub/Harbor, SPFS, GPU virtualization, TPM quota, project management, and monitoring.

---

## HDFS / DataSuite (DI) Integration

### Reading HDFS Files in AIS

**In Notebook (Python):**

```python
import pyarrow.parquet as pq
import pyarrow.fs as fs

# Connect to HDFS
hdfs = fs.HadoopFileSystem(host="namenode", port=9000)

# Read parquet table
table = pq.read_table(
    "hdfs://R2/projects/mlp_aip/hive/dev_mlp_aip/your_table",
    filesystem=hdfs
)
df = table.to_pandas()

# Write back to HDFS
import pandas as pd
pq.write_table(
    pa.Table.from_pandas(df),
    "hdfs://R2/projects/mlp_aip/hdfs/dev/output/result.parquet",
    filesystem=hdfs
)
```

**In Processing Job / Experiment:**
1. Create **Data Access** entry (credentials, HDFS path, read/write permissions)
2. Mount as input path (read-only) or output path (writable)
3. Read/write files from within your code at the configured mount path

### Supported HDFS File Formats

| Format | Recommendation |
|---|---|
| **Parquet** | ✅ Recommended — columnar, efficient |
| **ORC** | ✅ Supported |
| **CSV** | ✅ Supported |
| **JSON** | ✅ Supported |
| **Avro** | ✅ Supported |

### DI Integration Details

| Integration point | How it works |
|---|---|
| **AIS → DI (write)** | Processing Job writes output to HDFS; DI reads it |
| **DI → AIS (read)** | AIS reads from DI HDFS tables via Data Access + mount |
| **DI triggers AIS Workflow** | Create DI Marker in code → AIS workflow subscribes and auto-triggers |
| **AIS Workflow triggers DI** | HTTP task in workflow calls DI API |
| **Backfill** | Via DI platform → cascades to AIS workflows |

**DI Marker note:** Output markers must be **manually generated in code**. Auto-generated markers are not compatible with AIS workflow triggers.

**Task naming:** AIS HTTP tasks in DI are prefixed `aiswf_`.

### HDFS Limitations

- Hadoop V2 compatible only
- Specific namenode/port configuration required
- Read-only and write-only mounts are **separate** configurations
- No public bucket access for S3

---

## SPFS — Shopee Parallel Filesystem

**High-performance distributed storage from Shopee SPFS team.**

| Comparison | AIS Filesystem | SPFS |
|---|---|---|
| **Type** | Persistent, general purpose | High-performance parallel |
| **Use case** | Standard storage at /home/work | High-throughput I/O |
| **Setup** | Available by default | Requires application |
| **Linked via** | — | AIS filesystem link |

### How to Apply for SPFS

**First time (tenant-level):**
1. Contact: **jeck.huang@shopee.com**
2. Request storage quota allocation
3. Approval and provisioning

**Team member:**
1. Request SPFS storage with quota
2. Link to AIS filesystem in settings
3. Mount in Notebook or Experiment

### SPFS in Notebooks

- Mount via Filesystem selection at Notebook creation
- Used exactly like a normal filesystem (same paths)
- **Minimum resources:** 2c16g (2 CPU / 16 GB RAM) — needed for SPFS sidecar
- "Transport endpoint" errors = sidecar OOM → enable "Watcher Exclude Files" in VSCode settings

### SPBS (Shopee Platform Block Storage)

**SPBS is temporary storage only:**
- Mounted as optional storage in jobs
- **Deleted after job completion**
- Never use for permanent artifact storage
- Good for: large scratch space during processing

---

## ImageHub / Harbor (Container Registry)

### Overview

- **Harbor-based** container image registry
- **ImageHub (default):** Global registry
- **ImageHub-cn:** China region

### How to Build an Image

1. Write a **Dockerfile** (base image + deps + entry point)
2. Navigate to **ImageHub** in AIS
3. Upload Dockerfile + code
4. Platform builds, tests, and stores image
5. Reference image by name in Notebook / Processing Job / Experiment

### Dockerfile Specifications

```dockerfile
FROM your-base-image:version

# Install packages
RUN pip install -r requirements.txt -i https://pypi.garenanow.com/simple/

# Copy code
COPY ./src /home/work/src/

# Expose port (required for online services)
EXPOSE 8080

# Entry point (absolute path required)
ENTRYPOINT ["python", "/home/work/src/server.py"]
```

**Notes:**
- Use Shopee internal PyPI mirror: `https://pypi.garenanow.com/simple/`
- Build takes ~5–10 minutes
- First image pull may be slow

### Image Signing

- Required for **production services**
- Digital signature verifies image integrity
- If signing fails: consult "Harbor Image Signing Failure" documentation

---

## GPU Resources & Quota Management

### GPU Types Available

- NVIDIA A100
- NVIDIA H100
- NVIDIA V100
- Others (region-specific)

### How to Request GPUs

**In Experiment / Processing Job:**
1. Select resource package with GPU
2. Specify instance count
3. GPU virtualization supported (shared GPU via CUDA_VISIBLE_DEVICES)

### Resource Package

Pre-defined combinations of:
- CPU cores
- GPU count and type
- Memory (RAM)
- Local storage
- Shared memory (shm) — configurable

### CUDA_VISIBLE_DEVICES (GPU Virtualization)

```bash
# Example: use GPUs 0 and 2 only
export CUDA_VISIBLE_DEVICES=0,2

# In distributed training: each pod can see different GPU subsets
# Worker 0: CUDA_VISIBLE_DEVICES=0,1
# Worker 1: CUDA_VISIBLE_DEVICES=2,3
```

- Virtual GPU allocation at pod level
- Share physical GPU across multiple tasks
- Reduces memory overhead vs full GPU allocation

---

## How to Apply for TPM Quota

TPM = Token Units Per Minute (prepaid capacity for MaaS services).

### Process

1. **Tenant admin submits budget request:**
   - Total TPM quota needed
   - Justification and use cases
   - Internal review and approval

2. **Tenant admin allocates to projects:**
   - Navigate to Project → **Resource Management**
   - Specify TPM per project
   - Define per-service limits

3. **Per-service configuration:**
   - Create online service in MaaS
   - Select "Use TPM Quota" billing method
   - Specify standardized TPM allocation
   - Use platform TPM calculator for sizing

### Quota Monitoring

- Track usage in Dashboard (Project or Tenant level)
- Alert when approaching limit
- Adjust per-project allocations as needed

---

## Project Management

### Organization Structure

```
Tenant (top-level org)
└── Project 1 (resource container)
│   ├── Members + roles
│   ├── Resource quota (GPU, storage, TPM)
│   └── Independent billing
└── Project 2
    └── ...
```

### Create a Project (Tenant Admin)

1. Tenant Admin → **Project Management**
2. Click **"Create New Project"**
3. Configure: name, description, members
4. Set resource limits (max GPU, storage, TPM)
5. Assign budget

### Project Settings

- **Members and roles:** admin / member / viewer
- **Resource quotas:** CPU, GPU, storage limits
- **Auto-kill timeout:** max idle time for Notebooks (project admin sets this)
- **Billing settings:** TU or TPM preference
- **Notification preferences:** Seatalk, email

### API Keys (Per Project)

- Max **2 API Keys per project**
- Scoped to project resources
- Create via: **Tools → API Key → Create Key**

---

## Dashboard & Monitoring

### Tenant Dashboard
- Total resource usage across all projects
- Cost breakdown (TU consumed)
- Active services count
- Recent activities log

### Project Dashboard
- Running experiments and notebooks
- Active online services
- Service health summary

### Service Dashboard (per MaaS service)
- Request rate (req/s)
- Error rate
- Latency: p50 / p95 / p99
- Token usage (TU consumed)

---

## Global Settings (Tenant-Level)

| Setting Category | What it includes |
|---|---|
| **Tenant Info** | Name, description, region, contact |
| **Member Management** | Add/remove users, assign roles |
| **Integrations** | DataSuite (DI), Seatalk, external services |
| **Security** | API key management, access controls, audit logs |

---

## Message Center

**Notification types:**
- System notifications (platform updates)
- Service alerts (health degradation, quota exceeded)
- Workflow notifications (step completed, failed)
- User messages
- Announcements

**Configuration:**
- Notification preferences
- Alert thresholds
- Seatalk integration (AIS Robot)
- Email notifications (optional)
