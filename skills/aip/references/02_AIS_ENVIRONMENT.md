# AIS Development Environment

Covers three core interactive/compute modules: **Notebook**, **Processing Job**, and **Training Experiment**.

---

## Notebook Module

### What it is
Browser-based interactive development environment. Two IDE options:

| IDE | Best for |
|---|---|
| **JupyterLab** | Python-first interactive dev, data exploration, quick experiments |
| **VSCode** | Full IDE experience, multi-file projects, extensions, Git integration |

### Key Capabilities
- Terminal access to run shell commands
- Built-in Git support (internal git.garena.com repos)
- Install packages dynamically (`pip install`, `conda install`)
- Mount filesystems and datasets
- Launch Gradio for interactive web UIs
- Export notebook environment as a Docker image (reusable in experiments)
- Read/write HDFS files directly

### Lifecycle Rules
- **Kernel auto-shutdown every 2 weeks** — save work to filesystem, not just kernel memory
- Packages installed in Notebook persist until kernel shutdown; for permanence build custom image in ImageHub
- Auto-kill timeout configurable by project admin
- Creation requires: name, zone, filesystem (optional), dataset (optional), image, resource package

### SPFS in Notebooks
- Mount SPFS filesystem for high-throughput I/O
- Minimum resource for SPFS sidecar: **2c16g** (2 CPU / 16 GB RAM)
- "Transport endpoint" errors in VSCode = SPFS sidecar OOM → enable "Watcher Exclude Files" option

### Common Operations
```bash
# Clone internal repo
git clone https://git.garena.com/your-team/your-repo.git /home/work/repo/

# Install from Shopee internal PyPI mirror
pip install package-name -i https://pypi.garenanow.com/simple/

# Access HDFS
import pyarrow.fs as fs
hdfs = fs.HadoopFileSystem(host="namenode", port=9000)
```

---

## Processing Job Module

### What it is
Containerized data processing tasks. Think: scheduled ETL, batch transformations, large-scale preprocessing. Optionally distributed via Ray.

### Use Cases
- Extract-Transform-Load (ETL) from DI / HDFS
- Large-scale dataset preprocessing before training
- Batch computations
- DI workflow integration (triggered by upstream DI task)

### Configuration

| Field | Notes |
|---|---|
| **Image** | Docker image from ImageHub (official, personal, or public) |
| **Entry Point** | Bash command — **must be absolute path** |
| **Zone** | Datacenter — no cross-zone connectivity |
| **Input Path** | Mount HDFS, S3, or filesystem data (read-only) |
| **Output Path** | Writable mount for results |
| **CPU / GPU / Memory** | Resource package selection |
| **SPBS** | Optional temporary storage — deleted after job |
| **Multiple Replicas** | Supported; user handles exit logic |
| **Queuing timeout** | Default 20 min (not user-configurable currently) |

### Distributed Processing Job (Ray)
- Head pod + multiple worker pods
- Each worker can have different resource configs
- Examples: https://git.garena.com/shopee/MLP/aip-public/ray-user-guide

### Logging & Monitoring
- Custom log dir (`.log` files) → Shopee Log Platform
- Stdout/Stderr per step
- Grafana for resource monitoring
- Event logs for Kubernetes-level troubleshooting

### Template Support
- Save as template → reuse across projects
- Clone and rename existing jobs

---

## Training Experiment Module

### What it is
Launch and track containerized ML training jobs. An **Experiment** is a strategy; each **Run** is one trial.

```
Experiment (e.g., "fraud-detection-v2")
└── Run 1 (lr=0.001, batch=32)
└── Run 2 (lr=0.0001, batch=64)
└── Run 3 (lr=0.0005, batch=32)
```

### Two Training Types

#### Single-Instance Training
- One pod, CPU or GPU
- Simple training scenarios

#### Distributed Multi-Instance Training
- Multiple pods, coordinated PyTorch distributed training
- User implements distributed logic
- Platform handles communication setup
- Reference: "Guide for AIS PyTorch Distributed Training"

### Run Lifecycle (5 Steps)
1. **Run Preparation** — allocate resources
2. **Dataset Preparation** — mount datasets as read-only cache
3. **Model Preparation** — download pre-trained models from Model Repo
4. **Training** — execute entry point command
5. **Model Registration** — auto-register output to Model Repo

### Configuration

**Basic:**
- Experiment name, run name/description
- Edit permissions (share with team)
- Notifications via Seatalk AIS robot

**Environment:**
- Code from Git (clone address, branch, token, mount path)
- Zone, Image, Entry Point (absolute bash command)
- Resource package (instances × CPU/GPU/memory)
- Datasets (mounted read-only)
- TensorBoard: put `.events` files in `/home/work/tensorboard/`

**Advanced:**
- `Retry Times`: auto-retry on failure
- `Priority`: 1–10 (higher = higher; project admin only)
- `Filesystem`: persistent storage at `/home/work`
- `Pre-Trained Models`: from Model Repo (read-only mount)
- `Model Output Path`: auto-registers trained model to Model Repo
- `User Log Path`: directory for `.log` files
- Environment Variables: custom key:value pairs

### Monitoring
- **Run List:** compare columns across runs
- **TensorBoard:** live metric visualization
- **Grafana:** CPU/GPU/memory/disk usage
- **Logs:** user logs (Log Platform) + stdout/stderr per step
- **Events:** Kubernetes events for troubleshooting
- **Artifacts tab:** input/output datasets and models

### Experiment Tracking SDK

```python
# Install
pip install aip-metriclog

# Usage in training script
from aip_metriclog import MetricLogger

logger = MetricLogger()
logger.log_metric("loss", 0.5, step=100)
logger.log_metric("accuracy", 0.92, step=100)
logger.log_param("learning_rate", 0.001)
logger.log_param("batch_size", 32)
```

### GPU Virtualization
- `CUDA_VISIBLE_DEVICES` controls which physical GPUs are visible to a pod
- Virtual GPU allocation → share physical GPU across tasks
- Example: `CUDA_VISIBLE_DEVICES=0,2` limits pod to GPUs 0 and 2
- Reduces memory overhead vs. full GPU allocation

### Package Management
- **Best practice (production):** Build dependencies into Dockerfile in ImageHub
- **During development:** `pip install` / `conda install` in Notebook
- **Internal PyPI mirror:** `https://pypi.garenanow.com/simple/`
- Packages installed in Notebook reset every 2 weeks (kernel shutdown)

### Official Environment Variables (in Training Runs)

```bash
AIS_RUN_ID           # Unique run identifier — use in output paths
AIS_EXPERIMENT_ID    # Experiment ID
AIS_PROJECT_ID       # Project ID
AIS_ZONE             # Compute zone
AIS_IMAGE            # Container image used
```

### AIS Robot (Seatalk Notifications)
- Subscribe to "AIS robot" in Seatalk
- Enable "Notification" toggle on task details page
- Receive: run started, completed, failed; workflow status; service deployment status

---

## Zones (Important!)
- Zones = separate datacenters
- **No cross-zone connectivity** — cannot share resources between zones
- Must choose zone at job creation
- Cannot move running jobs between zones
- All I/O (HDFS, model repo, datasets) must be accessible from chosen zone
