---
name: smart-agent
description: "Query Shopee SMART KB Agent (Confluence-backed AI) for internal SOPs, policies, and operational context not in the local KB. Use when local main-kb/ has gaps on SPX/ops concepts, when you need Confluence policy docs, SOP details, internal metric definitions, or unfamiliar acronyms. Do NOT use for status/tracking codes. Triggers on: ask SMART, Confluence, SOP, internal docs, policy, operational process, hub operations, driver rules, COD rules."
---

# SMART KB Agent — External AI Tool

## What It Is
An AI agent deployed on Shopee's SMART platform with access to the company's Confluence KB and other internal sources. Use it when local KB gaps exist on SPX/ops concepts.

## When to Use
- Topic not covered in `main-kb/` (domain, tables, markets)
- Need Confluence policy docs, SOP details, or internal metric definitions
- Unfamiliar acronym or process in an ops context

## ⚠️ When NOT to Use
- **Status / tracking codes** (numeric TC values): SMART Agent does not have access to the SPX status code database. Use `main-kb/domain/parcel_lifecycle.md`, `main-kb/domain/status_dictionary.md`, or query `dim_spx_tracking_status_{cid}` live instead.

## ⚠️ Country Rule — Always Specify Market
SOPs, rules, and targets differ by country. **Always include the country** in the question.

- Single country: `"For Indonesia (ID), how does..."`
- Multi-country: `"For ID, TH, VN, PH, and MY — how does..."` OR run separate queries per country in parallel
- When running parallel queries, always specify one country per query for the most specific answers

## How to Invoke
```bash
# Single country question
bash scripts/ask_smart.sh "For Indonesia (ID), how many delivery attempts does a courier make?"

# Multi-country: run in parallel (one per country) for best specificity
bash scripts/ask_smart.sh "For Thailand (TH) specifically, how many delivery attempts..."
bash scripts/ask_smart.sh "For Vietnam (VN) specifically, how many delivery attempts..."
```

## Output Format
```
<agent response text — plain text, no thread_id>
```

## Common Error
```
curl: (6) Could not resolve host
```
**Fix:** Must be on Office Wifi or VPN. Intranet-only endpoint.

## Credentials
- Hash ID: `8r8xwg8u92ty5inj21wrnrc7`
- Key: stored in `scripts/ask_smart.sh` (do not print/log)
- User: read from `END_USER_EMAIL` in `.presto_creds.env` (do not hardcode)

## Known Strengths & Weaknesses (tested 2026-03-26)
| Topic type | Quality |
|---|---|
| Operational SOPs (driver, COD, hub ops) | ✅ High |
| Hub/station type definitions | ✅ High |
| SPX overview, lifecycle concepts | ✅ High |
| Pure metric definitions (DSR, CFR) | ⚠️ May not be indexed |
| Market-specific quirks (non-ID) | ⚠️ ID-biased responses |

Note: Responses may contain mixed Chinese text — content is still valid.

## After Getting a Response — Where to Store Findings

**Be selective. Not everything goes into the general KB.**

| Finding type | Where to store |
|---|---|
| Cross-cutting domain fact (SOP, lifecycle rule, hub definition, market policy) | `main-kb/domain/` or `main-kb/markets/{cid}.md` |
| Metric definition or calculation method | `main-kb/domain/metrics.md` |
| Insight relevant only to current analysis | `projects/{name}/` — project-local KB only |
| One-off data point (e.g. today's count, a specific station) | Do NOT store in KB at all |

**Good KB candidates:** delivery attempt rules, on-hold fault attribution, COT windows, hub assignment models, COD remittance rules.

**Bad KB candidates:** query-specific findings, per-project anomalies, transient metrics, anything unlikely to be reused across future analyses.

When in doubt, ask Matheus before writing to `main-kb/`.
