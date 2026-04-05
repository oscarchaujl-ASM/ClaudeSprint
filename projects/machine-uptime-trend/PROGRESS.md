# Machine Uptime Trend — PROGRESS

## Request
Graphical uptime trend (hours) for last 10 days for machines:
- CBS001PH2796
- CBSNC001PH2796
- CBSNC002PH2796

## Status
- [x] Project folder created
- [x] SQL query written (`scripts/machine_uptime_10d.sql`)
- [x] Chart script written (`scripts/plot_uptime_trend.py`)
- [ ] Data fetched from DataSuite (requires Shopee network)
- [ ] Chart generated (`outputs/machine_uptime_trend.png`)

## Source table
`dev_shopee_ssc_spx_biz.dws_asm_scada_layer_status_tab`

## Known limitations
- DataSuite API is only reachable from Shopee corporate network / VPN.
- Query must be run locally from a machine with network access.
- API returns max 2,000 rows per call.

## How to run (from ai-sql-agent-template/ root)

### Step 1 — Pull data + generate chart in one go
```bash
set -a && source .presto_creds.env.txt && set +a
python projects/machine-uptime-trend/scripts/plot_uptime_trend.py
```
This fetches data live, saves CSV to `data/uptime_results.csv`, and outputs chart to `outputs/machine_uptime_trend.png`.

### Step 2 (optional) — Re-plot from saved CSV without hitting DataSuite again
```bash
python projects/machine-uptime-trend/scripts/plot_uptime_trend.py \
  --csv projects/machine-uptime-trend/data/uptime_results.csv
```
