---
name: compassllm-models
description: "CompassLLM model reference — full capability matrix, rate limits, context lengths, and pricing for all available Compass and Qwen models. Use when choosing which CompassLLM model to use, comparing model capabilities, checking RPM limits, or verifying if a model supports function calling/vision/structured output. Triggers on: which compass model, model comparison, RPM limit, context length, compass-max vs compass-v2, model capabilities, free models list."
---

# CompassLLM — Model Reference

Sub-reference for **[compassllm.md](../compassllm/SKILL.md)**. Full model capability matrix, rate limits, and pricing.

---

## FREE Models (Self-deployed Plan — $0, No Approval Needed)

> **Only these models are approved for use without explicit budget approval from Matheus.**

### Compass In-house Models

| Model | Context | RPM | Function Call | Vision | Structured Output | Think | Notes |
|---|---|---|---|---|---|---|---|
| **`compass-max`** ⭐ | 8k | 120 | ✅ | ❌ | ✅ | ✅ (`think_mode`) | Recommended default |
| `compass-v2` | 32k | 30 | ✅ | ❌ | ✅ | ❌ | Long context; fine-tunable |
| `compass-vl` | 16k | 5 | ❌ | ✅ | ❌ | ❌ | Image understanding |
| `codecompass` | 64k | 10 | ✅ | ❌ | ❌ | ❌ | Code generation |
| `compass` (legacy) | — | 10 | ❌ | ❌ | ❌ | ❌ | Do not use for new work |

**Recommended defaults for compass models:** `temperature=0.4`, `top_p=0.85`

### Compass Embedding Models

| Model | Max Input Tokens | Dims Available | Recommended Dim | RPM | Languages |
|---|---|---|---|---|---|
| **`compass-embedding-v4`** ⭐ | 4k | 2560, 1024, 512, 256, 128 | **512** | 180 | EN, ZH, ID, PT, TH, VN, TL, MS |
| `compass-embedding-v3` | 8k | 3584, 1792, 896, 384, 128 | **384** | 30 | Same languages |

compass-embedding-v4 is the current recommended version — better multilingual performance, higher RPM limit.
Without `instruction` param, performance degrades up to 30%.

### Open-Source Models (In-house Deployed, $0)

| Model | Context | RPM | Function Call | Vision | Thinking | Notes |
|---|---|---|---|---|---|---|
| `Qwen2.5-32B-Instruct` | 32k | 30 | ❌ | ❌ | ❌ | General purpose |
| `Qwen2.5-VL-72B-Instruct` | 32k | 5 | ❌ | ✅ | ❌ | High-quality vision; resize images to ≤2000×2000 |
| `Qwen2.5-VL-7B-Instruct` | 32k | 5 | ❌ | ✅ | ❌ | Faster vision; ⚠️ garbled if image >2000×2000 |
| `QwQ-32B` | 32k | 30 | ❌ | ❌ | ✅ | Reasoning model — ⚠️ reasoning chain leakage at max_tokens≤1800 (see note) |
| `Qwen2.5-Coder-14B-Instruct` | 128k | 30 | ❌ | ❌ | ❌ | Code; very long context (128k) — ⭐ best for SQL learning (7.60/9 in Exp #2) |

---

## PAID Models (Require Budget Approval — DO NOT USE without Matheus approval)

The following models are accessible via CompassLLM but require either Senior Manager budget approval or GCP costs. Listed for reference only.

### Open-Source via GCP (Paid, require Partnered API Plan)

| Model | Context | Input $/1M | Output $/1M | Batch Input | Batch Output | Notes |
|---|---|---|---|---|---|---|
| `DeepSeek-R1` | 160k | $1.35 | $5.40 | $0.675 | $2.70 | Needs David's approval; no sensitive data |
| `DeepSeek-V3.1` | 160k | $0.60 | $1.70 | $0.30 | $0.85 | GCP-sourced; hybrid reasoning optional |
| `DeepSeek-V3.2` | 160k | $0.56 | $1.68 | — | — | |
| `gpt-oss-120b` | 128k | $0.09 | $0.36 | $0.045 | $0.18 | |
| `gpt-oss-20b` | 128k | $0.07 | $0.25 | $0.035 | $0.125 | |
| `Qwen3-Next-80B-A3B-Instruct` | 256k | $0.15 | $1.20 | — | — | Function calling supported |
| `Qwen3-Next-80B-A3B-Thinking` | 256k | $0.15 | $1.20 | — | — | Reasoning |
| `Qwen3-Coder-480B-A35B-Instruct` | 256k | $1.00 | $4.00 | $0.11 | $0.90 | |
| `Qwen3-235B-A22B-Instruct-2507` | 256k | $0.25 | $1.00 | $0.11 | $0.44 | Function calling supported |
| `kimi-k2-thinking` | 262k | $0.60 | $2.50 | — | — | Reasoning |
| `MiniMax-M2` | 197k | $0.30 | $1.20 | — | — | |
| `glm-5` | 200k | $1.00 | $3.20 | — | — | |

### External Proxies (All Paid — Partnered API Plan required)

**OpenAI API Proxy** (`https://compass.llm.shopee.io/docs/PLATFORM/openai-api-proxy`):
- gpt-5.2 (400k), gpt-5.1 / gpt-5 (128k–400k), gpt-4.1 / gpt-4o (128k)
- o4-mini / o3-mini / o3 (128k–200k), o1 / o1-mini (128k), gpt-4o-mini (128k)

**Claude API Proxy** (`https://compass.llm.shopee.io/docs/PLATFORM/claude-api-proxy`):
- Claude 4.6 Opus / 4.5 Opus (200k), Claude 4.6 Sonnet / 4.5 Sonnet (200k), Claude 4.5 Haiku (200k)
- Max output: Opus 4.6 = 128k tokens; Sonnet = 64k tokens

**Gemini API Proxy** (`https://compass.llm.shopee.io/docs/PLATFORM/gemini-api-proxy`):
- Gemini 3 Pro/Flash, Gemini 2.5 Pro/Flash, Gemini 2.5 Flash-Lite (all up to 1M context)

---

## Rate Limit Summary (FREE models only)

| Model | RPM | Batch API Limit |
|---|---|---|
| compass-max | 120 | No limit |
| compass-v2 | 30 | No limit |
| compass-vl | 5 | No limit |
| codecompass | 10 | No limit |
| compass (legacy) | 10 | No limit |
| compass-embedding-v3 | 30 | No limit |
| compass-embedding-v4 | 180 | No limit |
| Qwen2.5-32B-Instruct | 30 | No limit |
| Qwen2.5-VL-72B-Instruct | 5 | No limit |
| Qwen2.5-VL-7B-Instruct | 5 | No limit |
| QwQ-32B | 30 | No limit |
| Qwen2.5-Coder-14B-Instruct | 30 | No limit |

**Rate limit handling:** If you hit 429, use Batch API (no rate limits) or apply for RPM increase via the [RPM increase form](https://docs.google.com/spreadsheets/d/19v4UeNtxxokeXhKfs6NnY0HKtpnM932FrOrmYrFFxg0/edit).

---

## Batch-Eligible FREE Models

Models that can be used with the Batch API (see ../compassllm-batch/SKILL.md):

| Model | Batch Supported |
|---|---|
| compass-max | ✅ |
| compass-v2 | ✅ |
| compass-llvm (alias for compass-vl) | ✅ |
| codecompass | ✅ |
| Qwen2.5-32B-Instruct | ✅ |
| Qwen2.5-VL-72B-Instruct | ✅ |
| Qwen2.5-VL-7B-Instruct | ✅ |
| QwQ-32B | ✅ |
| Qwen2.5-Coder-14B-Instruct | ✅ |
| compass-embedding-v3 | ✅ (embeddings endpoint) |
| compass | ✅ (legacy) |

---

## Model Selection Guide

| Need | Use |
|---|---|
| General classification / extraction (short prompts) | `compass-max` |
| Long document processing (>8k prompt) | `compass-v2` |
| Image understanding | `compass-vl` or `Qwen2.5-VL-7B-Instruct` (faster) |
| Code generation / analysis | `codecompass` or `Qwen2.5-Coder-14B-Instruct` |
| Reasoning / math | `QwQ-32B` (use max_tokens≥4000 — see ⚠️ note below) |
| Text similarity / semantic search | `compass-embedding-v4` |
| Structured JSON output | `compass-max` or `compass-v2` |
| Very long context code | `Qwen2.5-Coder-14B-Instruct` (128k) |
| SQL factual extraction (magic numbers, hardcoded values, column enumeration) | `Qwen2.5-Coder-14B-Instruct` — validate all listed values against source SQL |
| Large SQL files (>150 lines) | `Qwen2.5-Coder-14B-Instruct` or `codecompass` — avoid `compass-max` (8k ctx overflow risk) |

### ⚠️ QwQ-32B Reasoning Leakage

QwQ-32B outputs its internal chain-of-thought reasoning as part of `response.choices[0].message.content` (not in a separate field). At `max_tokens=1800`, the reasoning chain (typically 3,000–8,000 chars) consumes the entire token budget before producing structured output. In Experiment #2, 8 of 30 calls (26.7%) produced empty, truncated, or buried-output responses.

**Mitigation options:**
1. Use `max_tokens≥4000` (or higher for complex queries)
2. Add to system prompt: `"Respond directly with your structured answer. Do not show your internal reasoning chain."`
3. For structured extraction tasks, prefer `Qwen2.5-Coder-14B-Instruct` which does not have this issue

---

## Fine-tuning

Only **`compass-v2`** supports fine-tuning (SFT). Training data must be JSONL with `{"messages": [...]}` format.
Fine-tuned models are accessible as `ft:compass-v2:suffix:job_id`.
Use the fine-tuning dashboard at `https://compass.llm.shopee.io/finetune`.
