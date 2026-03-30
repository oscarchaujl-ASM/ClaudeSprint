# H3 Geospatial Indexing Functions (Plugin: h3-presto)

**Source:** [foursquare/h3-presto](https://github.com/foursquare/h3-presto) — Presto/Trino plugin for [H3 Core Library](https://h3geo.org)
**Last Updated:** March 2026
**Plugin version:** Based on H3 v4 API (snake_case naming, `h3_` prefix)

---

## Overview

H3 is Uber's hexagonal hierarchical geospatial indexing system. It partitions the Earth's surface into hexagonal cells at 16 resolutions (0–15). The `h3-presto` plugin exposes ~48 SQL scalar functions in Trino/Presto.

**Key concepts:**
- **Cell:** A BIGINT representing a hexagonal (or pentagonal) tile at a given resolution
- **Resolution:** 0 (coarsest, ~4,357 km² avg hex) to 15 (finest, ~0.9 m² avg hex)
- **Directed Edge:** A BIGINT representing a directed edge between two adjacent cells
- **Vertex:** A BIGINT representing a vertex shared by cells

**Common resolutions for logistics / last-mile:**

| Resolution | Avg hex area | Avg edge length | Typical use case |
|---|---|---|---|
| 4 | 1,770 km² | 22.6 km | Country-level regional view |
| 7 | 5.16 km² | 1.22 km | City / district clustering |
| 8 | 0.74 km² | 0.46 km | Neighbourhood / hub catchment |
| 9 | 0.105 km² | 0.174 km | Street-level / driver zone |
| 10 | 0.015 km² | 0.066 km | Building / POI snapping |

---

## 1. Indexing Functions

### h3_latlng_to_cell(lat, lng, resolution) → BIGINT

**Description:** Converts a latitude/longitude coordinate to the H3 cell index at the given resolution.

**Signature:** `h3_latlng_to_cell(lat: DOUBLE, lng: DOUBLE, resolution: BIGINT) → BIGINT`

**Overload:** `h3_latlng_to_cell(point: GEOMETRY, resolution: BIGINT) → BIGINT`
(Accepts a Presto GEOMETRY point instead of separate lat/lng.)

**Parameters:**
- `lat` (DOUBLE): Latitude in degrees (-90 to 90)
- `lng` (DOUBLE): Longitude in degrees (-180 to 180)
- `resolution` (BIGINT): H3 resolution level (0–15)

**Return:** BIGINT — the H3 cell index containing the point. NULL on error.

**Example:**
```sql
-- Index a delivery location at resolution 9
SELECT h3_latlng_to_cell(-6.2088, 106.8456, 9) AS h3_cell;
-- Returns: 617700169518678015 (example)

-- Index from tracking table
SELECT shipment_id,
       h3_latlng_to_cell(latitude, longitude, 9) AS h3_cell
FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id
WHERE grass_date = '2026-03-28' AND grass_region = 'ID' AND tz_type = 'local'
  AND status = 4
LIMIT 100;
```

**Notes:**
- Returns NULL if lat/lng are out of range or resolution is invalid
- Resolution 9 (~174 m edge) is a good default for last-mile delivery analysis

---

### h3_cell_to_latlng(cell) → GEOMETRY

**Description:** Returns the center point of the cell as a Presto GEOMETRY (Point).

**Signature:** `h3_cell_to_latlng(cell: BIGINT) → GEOMETRY`

**Example:**
```sql
SELECT h3_h3_to_string(h3_cell) AS hex_str,
       h3_cell_to_latlng(h3_cell) AS center_point
FROM my_hexes;
```

---

### h3_cell_to_boundary(cell) → GEOMETRY

**Description:** Returns the polygon boundary of the cell as a Presto GEOMETRY (Polygon).

**Signature:** `h3_cell_to_boundary(cell: BIGINT) → GEOMETRY`

**Example:**
```sql
-- Get hex boundary for visualization
SELECT h3_h3_to_string(h3_cell) AS hex_str,
       h3_cell_to_boundary(h3_cell) AS hex_polygon
FROM delivery_hexes;
```

---

## 2. Inspection Functions

### h3_get_resolution(cell) → BIGINT

**Description:** Returns the resolution (0–15) of the given H3 index.

**Signature:** `h3_get_resolution(cell: BIGINT) → BIGINT`

**Example:**
```sql
SELECT h3_get_resolution(617700169518678015);
-- Returns: 9
```

---

### h3_get_base_cell_number(cell) → BIGINT

**Description:** Returns the base cell number (0–121) of the H3 index.

**Signature:** `h3_get_base_cell_number(cell: BIGINT) → BIGINT`

---

### h3_string_to_h3(hex_string) → BIGINT

**Description:** Converts a hex string representation (e.g., `'89754e64993ffff'`) to BIGINT.

**Signature:** `h3_string_to_h3(hex_string: VARCHAR) → BIGINT`

**Example:**
```sql
SELECT h3_string_to_h3('89754e64993ffff') AS h3_cell;
```

---

### h3_h3_to_string(cell) → VARCHAR

**Description:** Converts a BIGINT H3 index to its hex string representation.

**Signature:** `h3_h3_to_string(cell: BIGINT) → VARCHAR`

**Example:**
```sql
SELECT h3_h3_to_string(617700169518678015) AS hex_str;
-- Returns: '89754e64993ffff'
```

---

### h3_is_valid_cell(cell) → BOOLEAN

**Description:** Returns TRUE if the BIGINT is a valid H3 cell index.

**Signature:** `h3_is_valid_cell(cell: BIGINT) → BOOLEAN`

---

### h3_is_res_class_iii(cell) → BOOLEAN

**Description:** Returns TRUE if the cell has a Class III orientation. Odd resolutions (1, 3, 5, …) are Class III.

**Signature:** `h3_is_res_class_iii(cell: BIGINT) → BOOLEAN`

---

### h3_is_pentagon(cell) → BOOLEAN

**Description:** Returns TRUE if the cell is one of the 12 pentagons at its resolution.

**Signature:** `h3_is_pentagon(cell: BIGINT) → BOOLEAN`

---

### h3_get_icosahedron_faces(cell) → ARRAY(BIGINT)

**Description:** Returns the icosahedron face numbers (0–19) that the cell intersects.

**Signature:** `h3_get_icosahedron_faces(cell: BIGINT) → ARRAY(BIGINT)`

---

## 3. Traversal Functions

### h3_grid_disk(origin, k) → ARRAY(BIGINT)

**Description:** Returns all cells within grid distance k of origin (filled disk). This is the most commonly used neighbor-finding function.

**Signature:** `h3_grid_disk(origin: BIGINT, k: BIGINT) → ARRAY(BIGINT)`

**Parameters:**
- `origin` (BIGINT): Center H3 cell
- `k` (BIGINT): Radius in grid steps (0 = origin only, 1 = origin + 6 neighbors, etc.)

**Return:** ARRAY(BIGINT) — all cells within the disk. NULL on error.

**Example:**
```sql
-- Find all hexes within 2 hops of a delivery point
SELECT h3_grid_disk(h3_latlng_to_cell(-6.2088, 106.8456, 9), 2) AS nearby_hexes;

-- Expand to individual rows with UNNEST
SELECT hex_id
FROM (
  SELECT h3_grid_disk(h3_latlng_to_cell(-6.2088, 106.8456, 9), 1) AS disk
) t
CROSS JOIN UNNEST(disk) AS u(hex_id);
```

**Notes:**
- Size of output: 3k² + 3k + 1 cells (1 for k=0, 7 for k=1, 19 for k=2, 37 for k=3)
- Use sparingly in JOINs — each row generates an array; UNNEST can cause fan-out

---

### h3_grid_disk_unsafe(origin, k) → ARRAY(BIGINT)

**Description:** Same as h3_grid_disk but may return NULL near pentagons (faster).

**Signature:** `h3_grid_disk_unsafe(origin: BIGINT, k: BIGINT) → ARRAY(BIGINT)`

---

### h3_grid_ring_unsafe(origin, k) → ARRAY(BIGINT)

**Description:** Returns only the hollow ring of cells at exactly distance k (not the filled disk).

**Signature:** `h3_grid_ring_unsafe(origin: BIGINT, k: BIGINT) → ARRAY(BIGINT)`

**Example:**
```sql
-- Get the 6 immediate neighbors (ring at distance 1)
SELECT h3_grid_ring_unsafe(my_hex, 1) AS neighbors;
```

---

### h3_grid_distance(origin, destination) → BIGINT

**Description:** Returns the minimum grid distance (number of hops) between two cells.

**Signature:** `h3_grid_distance(origin: BIGINT, destination: BIGINT) → BIGINT`

**Example:**
```sql
-- Grid distance between two delivery hexes
SELECT h3_grid_distance(
  h3_latlng_to_cell(-6.2088, 106.8456, 9),
  h3_latlng_to_cell(-6.1751, 106.8650, 9)
) AS hex_hops;
```

**Notes:**
- Returns NULL if the distance cannot be computed (different pentagons, very far apart)
- At resolution 9, each hop ≈ 174 m — so 10 hops ≈ 1.74 km

---

### h3_grid_path_cells(origin, destination) → ARRAY(BIGINT)

**Description:** Returns a minimal-length contiguous path of cells between origin and destination (inclusive).

**Signature:** `h3_grid_path_cells(origin: BIGINT, destination: BIGINT) → ARRAY(BIGINT)`

---

### h3_cell_to_local_ij(origin, cell) → ARRAY(BIGINT)

**Description:** Converts a cell to local IJ coordinates relative to an origin cell.

**Signature:** `h3_cell_to_local_ij(origin: BIGINT, cell: BIGINT) → ARRAY(BIGINT)`

---

### h3_local_ij_to_cell(origin, i, j) → BIGINT

**Description:** Converts local IJ coordinates back to an H3 cell.

**Signature:** `h3_local_ij_to_cell(origin: BIGINT, i: BIGINT, j: BIGINT) → BIGINT`

---

## 4. Hierarchy Functions

### h3_cell_to_parent(cell, resolution) → BIGINT

**Description:** Returns the parent (coarser) cell at the given resolution.

**Signature:** `h3_cell_to_parent(cell: BIGINT, resolution: BIGINT) → BIGINT`

**Example:**
```sql
-- Roll up resolution-9 hexes to resolution-7 (city/district level)
SELECT h3_cell_to_parent(h3_cell, 7) AS district_hex,
       COUNT(*) AS delivery_count
FROM deliveries
GROUP BY 1;
```

**Notes:**
- Target resolution must be coarser (lower number) than the cell's current resolution
- Useful for multi-resolution aggregation: index at fine res, roll up to coarser for dashboards

---

### h3_cell_to_children(cell, resolution) → ARRAY(BIGINT)

**Description:** Returns all child cells at the finer resolution.

**Signature:** `h3_cell_to_children(cell: BIGINT, resolution: BIGINT) → ARRAY(BIGINT)`

**Notes:**
- Each hex has 7 children per resolution step. Going from res 7→9 = 7² = 49 children.
- Use cautiously — large resolution jumps produce huge arrays.

---

### h3_cell_to_center_child(cell, resolution) → BIGINT

**Description:** Returns the center child cell at the finer resolution.

**Signature:** `h3_cell_to_center_child(cell: BIGINT, resolution: BIGINT) → BIGINT`

---

### h3_compact_cells(cells) → ARRAY(BIGINT)

**Description:** Compacts a set of cells by replacing complete sets of children with their parent.

**Signature:** `h3_compact_cells(cells: ARRAY(BIGINT)) → ARRAY(BIGINT)`

---

### h3_uncompact_cells(cells, resolution) → ARRAY(BIGINT)

**Description:** Uncompacts cells to a target finer resolution.

**Signature:** `h3_uncompact_cells(cells: ARRAY(BIGINT), resolution: BIGINT) → ARRAY(BIGINT)`

---

## 5. Region Functions

### h3_polygon_to_cells(polygon, resolution) → ARRAY(BIGINT)

**Description:** Returns all H3 cells whose centers fall within the given polygon geometry.

**Signature:** `h3_polygon_to_cells(polygon: GEOMETRY, resolution: BIGINT) → ARRAY(BIGINT)`

**Example:**
```sql
-- Fill a hub catchment polygon with resolution-9 hexes
SELECT hex_id
FROM (
  SELECT h3_polygon_to_cells(
    ST_GeometryFromText('POLYGON((106.8 -6.3, 106.9 -6.3, 106.9 -6.2, 106.8 -6.2, 106.8 -6.3))'),
    9
  ) AS cells
) t
CROSS JOIN UNNEST(cells) AS u(hex_id);
```

**Notes:**
- Input must be a valid Presto GEOMETRY polygon
- Combine with Trino's built-in ST_* functions to construct geometries

---

### h3_cells_to_multi_polygon(cells) → GEOMETRY

**Description:** Converts a set of H3 cells back into a GEOMETRY MultiPolygon outlining the covered area.

**Signature:** `h3_cells_to_multi_polygon(cells: ARRAY(BIGINT)) → GEOMETRY`

---

## 6. Directed Edge Functions

### h3_are_neighbor_cells(a, b) → BOOLEAN

**Description:** Returns TRUE if the two cells are adjacent neighbors.

**Signature:** `h3_are_neighbor_cells(a: BIGINT, b: BIGINT) → BOOLEAN`

---

### h3_cells_to_directed_edge(origin, destination) → BIGINT

**Description:** Returns the directed edge index from origin to destination (must be neighbors).

**Signature:** `h3_cells_to_directed_edge(origin: BIGINT, destination: BIGINT) → BIGINT`

---

### h3_get_directed_edge_origin(edge) → BIGINT

**Description:** Returns the origin cell of a directed edge.

**Signature:** `h3_get_directed_edge_origin(edge: BIGINT) → BIGINT`

---

### h3_get_directed_edge_destination(edge) → BIGINT

**Description:** Returns the destination cell of a directed edge.

**Signature:** `h3_get_directed_edge_destination(edge: BIGINT) → BIGINT`

---

### h3_directed_edge_to_cells(edge) → ARRAY(BIGINT)

**Description:** Returns a 2-element array [origin, destination] for the directed edge.

**Signature:** `h3_directed_edge_to_cells(edge: BIGINT) → ARRAY(BIGINT)`

---

### h3_origin_to_directed_edges(cell) → ARRAY(BIGINT)

**Description:** Returns all 6 directed edges originating from the cell (5 for pentagons).

**Signature:** `h3_origin_to_directed_edges(cell: BIGINT) → ARRAY(BIGINT)`

---

### h3_directed_edge_to_boundary(edge) → GEOMETRY

**Description:** Returns the geographic line geometry of the directed edge.

**Signature:** `h3_directed_edge_to_boundary(edge: BIGINT) → GEOMETRY`

---

## 7. Vertex Functions

### h3_cell_to_vertex(cell, vertex_num) → BIGINT

**Description:** Returns the vertex index for a specific vertex of the cell (0–5 for hexagons, 0–4 for pentagons).

**Signature:** `h3_cell_to_vertex(cell: BIGINT, vertex_num: BIGINT) → BIGINT`

---

### h3_cell_to_vertexes(cell) → ARRAY(BIGINT)

**Description:** Returns all vertex indexes for the cell.

**Signature:** `h3_cell_to_vertexes(cell: BIGINT) → ARRAY(BIGINT)`

---

### h3_vertex_to_latlng(vertex) → GEOMETRY

**Description:** Returns the geographic point of a vertex.

**Signature:** `h3_vertex_to_latlng(vertex: BIGINT) → GEOMETRY`

---

### h3_is_valid_vertex(vertex) → BOOLEAN

**Description:** Returns TRUE if the index is a valid H3 vertex.

**Signature:** `h3_is_valid_vertex(vertex: BIGINT) → BOOLEAN`

---

## 8. Measurement & Utility Functions

### h3_get_hexagon_area_avg(resolution, unit) → DOUBLE

**Description:** Returns the average hexagon area at the given resolution.

**Signature:** `h3_get_hexagon_area_avg(resolution: BIGINT, unit: VARCHAR) → DOUBLE`

**Parameters:**
- `unit`: `'km2'` for square kilometers, `'m2'` for square meters

**Example:**
```sql
SELECT h3_get_hexagon_area_avg(9, 'km2');
-- Returns: 0.1053 (≈105,300 m²)
```

---

### h3_cell_area(cell, unit) → DOUBLE

**Description:** Returns the exact area of a specific cell.

**Signature:** `h3_cell_area(cell: BIGINT, unit: VARCHAR) → DOUBLE`

**Parameters:**
- `unit`: `'km2'`, `'m2'`, or `'rads2'`

---

### h3_get_hexagon_edge_length_avg(resolution, unit) → DOUBLE

**Description:** Returns the average hexagon edge length at the given resolution.

**Signature:** `h3_get_hexagon_edge_length_avg(resolution: BIGINT, unit: VARCHAR) → DOUBLE`

**Parameters:**
- `unit`: `'km'` or `'m'`

---

### h3_edge_length(edge, unit) → DOUBLE

**Description:** Returns the exact length of a directed edge.

**Signature:** `h3_edge_length(edge: BIGINT, unit: VARCHAR) → DOUBLE`

**Parameters:**
- `unit`: `'km'`, `'m'`, or `'rads'`

---

### h3_great_circle_distance(lat1, lng1, lat2, lng2, unit) → DOUBLE

**Description:** Haversine (great-circle) distance between two lat/lng points.

**Signature:** `h3_great_circle_distance(lat1: DOUBLE, lng1: DOUBLE, lat2: DOUBLE, lng2: DOUBLE, unit: VARCHAR) → DOUBLE`

**Parameters:**
- `unit`: `'km'`, `'m'`, or `'rads'`

**Example:**
```sql
-- Distance between Jakarta hub and delivery point
SELECT h3_great_circle_distance(-6.2088, 106.8456, -6.1751, 106.8650, 'km') AS dist_km;
-- Returns: ~4.2 km
```

---

### h3_get_num_cells(resolution) → BIGINT

**Description:** Returns the total number of H3 cells at the given resolution.

**Signature:** `h3_get_num_cells(resolution: BIGINT) → BIGINT`

**Example:**
```sql
SELECT h3_get_num_cells(9);
-- Returns: 4,842,432,842
```

---

### h3_get_res0_cells() → ARRAY(BIGINT)

**Description:** Returns all 122 resolution-0 base cells.

**Signature:** `h3_get_res0_cells() → ARRAY(BIGINT)`

---

### h3_get_pentagons(resolution) → ARRAY(BIGINT)

**Description:** Returns the 12 pentagon cells at the given resolution.

**Signature:** `h3_get_pentagons(resolution: BIGINT) → ARRAY(BIGINT)`

---

## SPX Last-Mile Usage Patterns

### Pattern 1: Hexagonal delivery heatmap

```sql
-- Aggregate delivered parcels into resolution-8 hexes for a heatmap
WITH deliveries AS (
  SELECT shipment_id,
         JSON_EXTRACT_SCALAR(content, '$.driver_id') AS driver_id,
         h3_latlng_to_cell(
           CAST(JSON_EXTRACT_SCALAR(content, '$.lat') AS DOUBLE),
           CAST(JSON_EXTRACT_SCALAR(content, '$.lng') AS DOUBLE),
           8
         ) AS h3_r8
  FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id
  WHERE grass_date = '2026-03-28'
    AND grass_region = 'ID'
    AND tz_type = 'local'
    AND status = 4
)
SELECT h3_h3_to_string(h3_r8) AS hex_id,
       h3_cell_to_latlng(h3_r8) AS center_point,
       COUNT(DISTINCT shipment_id) AS parcels,
       COUNT(DISTINCT driver_id) AS drivers
FROM deliveries
WHERE h3_r8 IS NOT NULL
GROUP BY h3_r8
ORDER BY parcels DESC;
```

### Pattern 2: Multi-resolution rollup

```sql
-- Index at res 9, then roll up to res 7 for district-level view
SELECT h3_h3_to_string(h3_cell_to_parent(h3_r9, 7)) AS district_hex,
       COUNT(*) AS parcels,
       APPROX_DISTINCT(driver_id) AS drivers
FROM delivery_hexes
GROUP BY 1;
```

### Pattern 3: Nearby-hex spatial join (catchment analysis)

```sql
-- Find all deliveries within 2 hex-hops of each hub center
WITH hub_hexes AS (
  SELECT hub_id, h3_latlng_to_cell(hub_lat, hub_lng, 9) AS hub_h3
  FROM hub_locations
),
hub_catchment AS (
  SELECT hub_id, hex_id
  FROM hub_hexes
  CROSS JOIN UNNEST(h3_grid_disk(hub_h3, 2)) AS t(hex_id)
)
SELECT hc.hub_id, COUNT(*) AS catchment_deliveries
FROM hub_catchment hc
JOIN delivery_hexes dh ON dh.h3_r9 = hc.hex_id
GROUP BY 1;
```

### Pattern 4: Haversine distance in SQL

```sql
-- Great-circle distance from hub to delivery point
SELECT shipment_id,
       h3_great_circle_distance(hub_lat, hub_lng, dlv_lat, dlv_lng, 'km') AS distance_km
FROM deliveries_with_coords;
```

### Pattern 5: Polygon fill for zone coverage

```sql
-- Fill a custom zone polygon with hexes
SELECT hex_id
FROM (
  SELECT h3_polygon_to_cells(
    ST_GeometryFromText('POLYGON((106.8 -6.3, 106.9 -6.3, 106.9 -6.2, 106.8 -6.2, 106.8 -6.3))'),
    9
  ) AS cells
) t
CROSS JOIN UNNEST(cells) AS u(hex_id);
```

---

## Performance Notes

1. **h3_latlng_to_cell is CPU-only** — no I/O, very fast. Safe to use on 100M+ row tables in SELECT.
2. **h3_grid_disk + UNNEST causes row fan-out** — k=2 produces 19 rows per input row. Always aggregate after UNNEST, never before.
3. **h3_cell_to_children can explode memory** — res 7→15 = 7⁸ = 5.7M children per cell. Limit resolution jumps to ≤3 levels.
4. **BIGINT representation is preferred** — avoid string conversions in JOINs and GROUP BYs. Convert to string only for display/export.
5. **Partition filters still required** — H3 functions do not replace grass_date/grass_region/tz_type filters. Always apply partition pruning first.
6. **NULL propagation** — all H3 functions return NULL on invalid input. Use WHERE h3_cell IS NOT NULL after indexing to filter bad coordinates.

---

## Resolution Quick Reference

| Res | Avg hex area (km²) | Avg edge (km) | Num cells | Use case |
|---|---|---|---|---|
| 0 | 4,357,449 | 1,108 | 122 | Global |
| 1 | 609,788 | 419 | 842 | Continent |
| 2 | 86,802 | 158 | 5,882 | Large country |
| 3 | 12,393 | 59.8 | 41,162 | State/province |
| 4 | 1,770 | 22.6 | 288,122 | Metro area |
| 5 | 252.9 | 8.54 | 2,016,842 | City |
| 6 | 36.13 | 3.23 | 14,117,882 | Town |
| 7 | 5.161 | 1.22 | 98,825,162 | District |
| 8 | 0.7373 | 0.461 | 691,776,122 | Neighbourhood |
| 9 | 0.1053 | 0.174 | 4,842,432,842 | Street block |
| 10 | 0.01505 | 0.066 | 33,897,029,882 | Sub-block |
| 11 | 0.002149 | 0.025 | 237,279,209,162 | Building |
| 12–15 | <0.001 | <0.01 | >1T | Sub-building |

---

## External References

- **H3 Core Docs:** https://h3geo.org/docs
- **H3-Presto Plugin:** https://github.com/foursquare/h3-presto
- **H3 Resolution Table:** https://h3geo.org/docs/core-library/restable
- **H3 Java Bindings (underlying lib):** https://github.com/uber/h3-java
