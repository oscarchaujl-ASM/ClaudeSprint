# Model Repository (Model Repo)

Centralized model store for versioning, sharing, and lifecycle management of ML models.

---

## What Model Repo Does

| Capability | Detail |
|---|---|
| **Versioning** | Multiple versions per model with metadata |
| **File management** | Store weights, configs, documentation |
| **Collaboration** | Share across team; configurable edit permissions |
| **Integration** | Links to Training Experiments (auto-register output) and MaaS (deploy from repo) |
| **Backup** | Manual or automatic replication for disaster recovery |

All project members can **view** models; edit access is configurable per repo.

---

## Supported Model Formats

- PyTorch (`.pt`, `.pth`)
- TensorFlow (SavedModel, `.pb`)
- ONNX (`.onnx`)
- Custom formats (with specification metadata)

---

## Creating a Model Repo (Collection)

1. Navigate to **Model Repo** in AIS
2. Click **+New Model Repo**
3. Fill in: Name, Description, Edit Permissions
4. Done — this creates the container; add versions next

---

## Adding a Model Version

### Method 1: CLI Upload (Recommended for CI/CD)

```bash
# Login first
ais login --email user@shopee.com --token TOKEN --host https://ais.mlp.shopee.io

# Upload model files
ais model upload \
  --model_id=123 \
  --version_name="v1.0" \
  --version_desc="Trained on March 2026 data" \
  --file="./modelfiles/" \
  --project=456 \
  --enable_sync
```

### Method 2: Web Upload

1. Click **+New Version** on Model Repo details page
2. Choose source: **HDFS**, **S3**, or **HuggingFace**
3. Configure: version name, description, source path, HF token (if from HF)

### Method 3: Auto-register from Experiment

During run creation → **Advanced Configuration** → **Model Output Paths**:
- Mode: new repo or existing repo
- Version name
- Output path in container

After training completes, platform automatically registers the model.

---

## Downloading a Model

```bash
ais model download \
  --model_id=123 \
  --version_id=456 \
  --output_path="./downloaded_model/" \
  --project=789
```

---

## Syncing Models Across Regions

```bash
ais model sync --model_id 123 --project 456 --version_id 789
```

Synchronizes model versions across regions (SG supported currently).

---

## Model Backup

**Why back up:** Protects against cluster failure or accidental deletion.

**Automatic Backup:**
1. Model Repo Management page → **Backup Setting**
2. Enable automatic backup
3. New versions auto-backed up on upload

**Manual Backup:**
1. Click **Back up** on specific version
2. Select region (SG currently)
3. Status: Backing up → Backed up

**Important:** Backups consume quota. Only back up what matters.

**P0 / P1 Services:** Require backed-up models. Enable backup before deploying production services.

---

## Using Models in Other Modules

### In Online Services (MaaS)
1. Create service in MaaS
2. Select model in **Service Information**
3. Model must have: Upload Status = Checked, Availability Status = Ready, Commercial Use Approval ≠ Disapproved

### In Experiments (Pre-trained)
1. During run creation → **Pre-Trained Models** field
2. Mounted as read-only artifact at specified path

### In Notebooks
```bash
ais model download --model_id=ID --version_id=VID --output_path="./models/" --project=PID
```

---

## Model Specification

Required metadata:
- Name, version, description
- Framework (PyTorch, TensorFlow, etc.)
- Input/output specifications
- Dependencies and version requirements

---

## Model Conversion Config

Defines rules for transforming between model formats:
- PyTorch → ONNX
- TensorFlow → optimized format
- Quantization configs (int4, int8, fp8)

---

## ImageHub (Container Image Registry)

Although not strictly "model" related, ImageHub manages the Docker images used by all AIS modules.

### What it is
- Harbor-based container image registry
- **ImageHub (default):** Global registry
- **ImageHub-cn:** China region

### Building an Image
1. Write **Dockerfile** (base image, dependencies, entrypoint)
2. Upload Dockerfile + code to ImageHub
3. Platform builds → tests → stores image
4. Use in Notebook / Processing Job / Experiment by selecting image name

### Image Signing
- Required for **production services**
- Digital signature verifies image integrity
- If signing fails: see "Harbor Image Signing Failure" docs

### Dockerfile Specifications
- Must expose required ports for online services
- Absolute path entry points
- Install internal packages from: `https://pypi.garenanow.com/simple/`
- Build takes ~5–10 minutes; first pull may be slow

---

## Deprecated

- **`modelrepo` CLI** is deprecated → use `ais model` commands instead
- Old upload syntax no longer recommended; migrate to current `ais model upload`
