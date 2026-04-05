-- Machine Uptime Trend — 5 Mar to 12 Mar 2026
-- Station: 2796 (PH) | Machines: CBS001, CBSNC001, CBSNC002
-- Uptime per machine per layer per day (9 lines: 3 machines x 3 layers)

WITH raw AS (
  SELECT
    station_id,
    machine_number,
    layer_id,
    DATE(FROM_UNIXTIME(timestamp_bucket)) AS create_date,
    layer_status_description,
    timestamp_bucket,
    LEAD(timestamp_bucket) OVER (
      PARTITION BY
        station_id,
        machine_number,
        layer_id,
        DATE(FROM_UNIXTIME(timestamp_bucket))
      ORDER BY timestamp_bucket
    ) AS next_ts
  FROM dev_shopee_ssc_spx_biz.dws_asm_scada_layer_status_tab
  WHERE
    DATE(FROM_UNIXTIME(timestamp_bucket)) >= DATE '2026-03-05'
    AND DATE(FROM_UNIXTIME(timestamp_bucket)) <= DATE '2026-03-12'
    AND station_id = '2796'
    AND machine_number IN (
      'CBS001PH2796',
      'CBSNC001PH2796',
      'CBSNC002PH2796'
    )
),

layer_uptime AS (
  SELECT
    create_date,
    machine_number,
    layer_id,
    SUM(
      CASE
        WHEN layer_status_description = 'Operating' AND next_ts IS NOT NULL
        THEN (next_ts - timestamp_bucket)
        ELSE 0
      END
    ) AS uptime_seconds
  FROM raw
  WHERE next_ts IS NOT NULL
  GROUP BY 1, 2, 3
)

-- Final: uptime per machine per layer per day
SELECT
  create_date,
  machine_number,
  layer_id,
  ROUND(uptime_seconds / 3600.0, 2) AS uptime_hours
FROM layer_uptime
ORDER BY machine_number, layer_id, create_date
