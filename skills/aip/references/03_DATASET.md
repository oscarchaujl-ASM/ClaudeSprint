# AIS Dataset Management

Covers dataset storage, upload, the AIS Dataset format, CLI, SDK, AI-Tag labeling, and LLM dataset formats.

---

## Dataset Scales & Architecture

AIS defines three dataset scales based on file count and total size:

| Scale | Threshold | Storage Mode |
|---|---|---|
| **Small** | < 20M files AND < 4TB | Direct network filesystem mount |
| **Medium** | < 20M files AND < 4TB | Direct network filesystem mount |
| **Large** | ≥ 20M files OR ≥ 4TB | **Separated-storage** (SDK-based access) |

**Why large datasets can't be mounted:**
- Filesystem `struct dentry` system degrades at ~700K files per directory
- Network filesystem performance collapses at 20M+ files
- Solution: separated-storage architecture

### Separated-Storage Architecture
- **Annotation files** (usually small count): mounted as normal filesystem
- **Media files** (may be millions): stored separately, accessed via SDK
- Platform provides SDK for reading media data
- No direct filesystem mount for media files

---

## Supported Data Sources

| Source | Description |
|---|---|
| **HDFS** | Hadoop Distributed File System |
| **S3** | Object storage (requires Data Infra approval) |
| **USS Filesystem** | Mounted filesystems via USS |
| **SPBS** | Shopee Platform Block Storage (temporary only) |

---

## AIS Dataset Format

The AIS Dataset Format is the **platform-readable standard**. Using it unlocks:
1. Large-scale dataset support
2. Incremental data upload
3. Dataset load acceleration
4. Dataset visualization (under construction)
5. Data analysis (under construction)
6. Data mining (in planning)

### Workflow to Create a Dataset
1. Prepare data in S3 or HDFS
2. Create **Data Access** entry (credentials, path, permissions)
3. Create Dataset entry with format specification
4. Upload through AIS platform
5. Platform verifies and catalogs
6. Use in training by mounting or SDK

### Incremental Upload
- Add new data to existing datasets without re-uploading everything
- Supports versioning of incremental commits

### Mount Types
- **Direct mount:** Full filesystem mounted at container path
- **Read-only cache:** Cached dataset (does not count against pod memory quota)
- Both support incremental datasets

---

## Dataset CLI

```bash
# General pattern
ais data <action> <resource> [args...] [flags...]

# Login first
ais login --email user@shopee.com --token TOKEN --host https://ais.mlp.shopee.io
```

Supports: create, delete, list, mount dataset commits.

---

## Dataset SDK

```python
from shopee_ais.dataset import Dataset, DataLoader

# Load registered AIS Dataset by ID
dataset = Dataset.load(dataset_id="123")

# Use in training loop
loader = DataLoader(dataset, batch_size=32)
for batch in loader:
    # training logic
    pass
```

---

## Dataset Format for Tuning (LLM Fine-tuning)

LLM fine-tuning requires structured instruction-response pairs:

```json
{
  "messages": [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "What is the capital of France?"},
    {"role": "assistant", "content": "The capital of France is Paris."}
  ]
}
```

**Format requirements:**
- OpenAI message format compatibility
- Task-specific tagging (see AI-Tag / LLM Dataset Task Tag guide)
- Instruction-response pairs for SFT; prompt + reward signal for GRPO

---

## AI-Tag (Labeling System)

**Purpose:** Annotate and label datasets for training and evaluation.

### Supported Annotation Types
- Image: bounding boxes, classification, segmentation
- Text: classification, NER (Named Entity Recognition)
- Custom annotation tasks
- LLM response quality rating

### Labeling Workflow
1. Create a new labeling task
2. Import unlabeled data
3. Configure task parameters (annotation type, labels)
4. Assign to annotators
5. Quality review (reviewer role)
6. Export labeled dataset in AIS format

### Roles
- **Annotator:** Performs labeling
- **Reviewer:** QA and approval
- **Admin:** Creates tasks, manages members

---

## LLM Dataset Task Tag Guide

Tags are applied to datasets before fine-tuning CompassLLMs:

| Tag Category | Examples |
|---|---|
| **Data type** | instruction, conversation, code |
| **Quality level** | human-written, synthetic |
| **Domain** | general, domain-specific |
| **Language** | en, zh, id, th, ... |
| **Custom** | User-defined tags |

Tags help the platform and team understand dataset composition and quality.

---

## Key Limitations & Gotchas

- **Large datasets (>20M files):** Cannot mount directly; must use separated-storage + SDK
- **Single directory limit:** ~700K files before scan performance degrades
- **SPBS storage is temporary:** Deleted after job completion — never use for persistent artifacts
- **S3 access:** Requires prior approval from Data Infra team
- **Dataset visualization / analysis:** Under construction as of documentation date
- **Data mining (auto-generate datasets):** In planning stage only
