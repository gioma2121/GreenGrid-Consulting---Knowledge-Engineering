# GreenGrid NL — Renewable Energy Siting via Knowledge Graph

A knowledge engineering project that combines Dutch geospatial open data, a Neo4j knowledge graph, and an interactive Dash dashboard to identify optimal municipalities for wind and solar energy deployment in the Netherlands.

---

## What it does

GreenGrid NL answers spatial siting questions like:

- Which municipalities have high hybrid energy potential, low Natura 2000 conflict, and good grid access?
- Which clusters of adjacent municipalities together offer large contiguous areas of available land?
- Which protected nature sites are the binding constraint for the top wind-scoring municipalities?

These are answered through Cypher queries over a Neo4j knowledge graph, and visualised through a three-page web dashboard.

---

## Architecture

```
Raw data (GeoPackage / rasters / OSM)
        ↓
greengrid_analysis.py   ← builds greengrid_full.gpkg (scores, parcels, natura2000)
fetch_grid.py           ← adds OSM power line layer + grid_distance_km
fetch_cbs.py            ← patches population density + provincie_naam from CBS/PDOK
        ↓
greengrid_full.gpkg     ← single source of truth for all spatial data
        ↓
load_kg.py              ← loads everything into Neo4j
        ↓
Neo4j knowledge graph   ← queried by the dashboard + NL→Cypher backend
        ↓
app.py (Dash)           ← interactive web dashboard
```

---

## Knowledge Graph Schema

### Node types

| Label | Description |
|---|---|
| `Municipality` | 342 Dutch municipalities with energy scores, land availability, population, and conflict level |
| `Province` | 12 Dutch provinces |
| `Natura2000Site` | 209 EU-protected nature areas |
| `GridSegment` | OSM power line segments (~20k) |
| `Conflict` | Reified conflict between a municipality and a Natura 2000 site (overlap ≥ 15%) |
| `ConflictLevel` | Singleton: none / low / medium / high |
| `EnergyTechnology` | Singleton: Wind / Solar / Hybrid |
| `LandUseCategory` | Singleton: Arable / Permanent Grassland / Other Agricultural |
| `CropType` | BL (Bouwland) / GL (Grasland) / OV (Overig) |
| `Parcel` *(Tier 2)* | Individual agricultural parcels (1.29M, optional) |

### Relationships

| Relationship | From → To | Condition / Properties |
|---|---|---|
| `BELONGS_TO_PROVINCE` | `Municipality` → `Province` | Always; derived from PDOK spatial join |
| `ADJACENT_TO` | `Municipality` ↔ `Municipality` | Geometries share a border (50m buffer) |
| `NEAR_TO` | `Municipality` ↔ `Municipality` | Top-10 nearest centroids; has `distance_km` |
| `OVERLAPS_WITH` | `Natura2000Site` → `Municipality` | Spatial overlap > 0.1 ha; has `overlap_pct`, `overlap_ha` |
| `NEAREST_GRID_SEGMENT` | `Municipality` → `GridSegment` | Nearest OSM power line to centroid; has `distance_km` |
| `SUITABLE_FOR` | `Municipality` → `EnergyTechnology` | Always (one per tech); has `score` ∈ [0, 1] |
| `IS_ABOUT` | `Conflict` → `Municipality` | overlap_pct ≥ 15% |
| `WITH_SITE` | `Conflict` → `Natura2000Site` | overlap_pct ≥ 15% |
| `HAS_LEVEL` | `Conflict` → `ConflictLevel` | low (15–40%) / medium (40–70%) / high (70–100%) |
| `SUBCLASS_OF` | `CropType` → `LandUseCategory` | Hardcoded crop taxonomy |
| `LOCATED_IN` *(Tier 2)* | `Parcel` → `Municipality` | Spatial within |
| `HAS_CROP_TYPE` *(Tier 2)* | `Parcel` → `CropType` | From BRP gewasgroep code |

---

## Data Sources

| Data | Source | File |
|---|---|---|
| Municipality boundaries | CBS BestuurlijkeGebieden 2025 | `data/raw/BestuurlijkeGebieden_2025.gpkg` |
| Agricultural parcels | RVO BRP 2025 | `data/raw/brpgewaspercelen_definitief_2025.gpkg` |
| Wind power density | Global Wind Atlas (100m) | `data/raw/NLD_wind-speed_100m.tif` |
| Solar PV output | Global Solar Atlas (PVOUT) | `data/raw/.../PVOUT.tif` |
| Natura 2000 boundaries | RIVM | `data/raw/natura2000.gpkg` |
| Power grid lines | OpenStreetMap Overpass API | fetched by `fetch_grid.py` |
| Population density | CBS Statline table 70072ned | fetched by `fetch_cbs.py` |
| Province mapping | PDOK WFS gebiedsindelingen 2024 | fetched by `fetch_cbs.py` |

---

## Setup

### Prerequisites

```bash
pip install -r requirements.txt
```

A running Neo4j instance is required. Set credentials via environment variables:

```bash
export NEO4J_URI=bolt://localhost:7687
export NEO4J_USER=neo4j
export NEO4J_PASS=your_password
```

Or edit the `CONFIG` block at the top of `load_kg.py`.

### Building the data pipeline

Run scripts in this order:

```bash
# 1. Compute energy scores and build the GeoPackage
python src/dataset/greengrid_analysis.py

# 2. Add OSM power grid layer and grid_distance_km per municipality
python src/dataset/fetch_grid.py

# 3. Add population density and province mapping (CBS + PDOK)
python src/dataset/fetch_cbs.py

# 4. Load the knowledge graph into Neo4j (Tier 1 — ~1000 nodes, ~8000 edges)
python src/dataset/load_kg.py

# Optional: also load 1.29M parcel nodes (Tier 2, memory-intensive)
python src/dataset/load_kg.py --parcels
```

### Running the dashboard

```bash
python app.py
# Open http://127.0.0.1:8050
```

---

## Dashboard Pages

| Page | Description |
|---|---|
| **Map** (`/`) | Choropleth map of the Netherlands coloured by energy score, with filters for conflict level, land area, grid distance, and population density |
| **Analytics** (`/analytics`) | Charts and rankings — top municipalities by technology, province-level summaries, conflict distribution |
| **Knowledge Graph** (`/kg`) | Interactive graph explorer backed by the Neo4j KG; supports natural language queries via NL→Cypher |

---

## Competency Questions

Predefined Cypher queries for the five core competency questions are in `competency_queries.cypher`:

- **CQ1** — Multi-constraint siting filter (hybrid score, conflict, grid, population)
- **CQ2** — Contiguous low-conflict municipal clusters by adjacency or proximity
- **CQ3** — Natura 2000 sites most often blocking top wind municipalities
- **CQ4** — Province-level conflict level distribution
- **CQ5** — Dominant crop types in conflict-free municipalities *(requires Tier 2)*

---

## Project Structure

```
.
├── requirements.txt
├── README.md
├── app.py
│     
├── src/
│   ├── dataset/                      # data → GeoPackage → Neo4j
│   │   ├── greengrid_analysis.py     # Main scoring pipeline
│   │   ├── fetch_grid.py             # OSM power grid fetch
│   │   ├── fetch_cbs.py              # CBS/PDOK population + province fetch
│   │   └── load_kg.py                # Neo4j loader (Tier 1 + optional Tier 2)
│   │
│   ├── dashboard/                    # Dash web application
│   │   ├── nl_cypher.py              # Natural language → Cypher translation
│   │   └── pages/
│   │       ├── home.py               # Map page
│   │       ├── analytics.py          # Analytics page
│   │       └── kg.py                 # Knowledge graph explorer page
│   │
│   └── other/                        # Knowledge graph artifacts + exploratory scripts
│       ├── schema.cypher             # Neo4j constraints and indexes
│       ├── competency_queries.cypher # Validation queries
│       ├── analysis.py
│       ├── preprocessing.py
│       └── plot_grid.py
│
├── data/
│   ├── raw/                          # Input rasters and GeoPackages (not in git)
│   └── processed/                    # greengrid_full.gpkg, greengrid_scores.gpkg (not in git)
│
└── figs/                             # Output maps and visualisations
```




## Competency Questions and Cypher Queries

Five competency questions (CQs) were defined to validate that the knowledge graph answers the client's research questions. These are implemented in `competency_queries.cypher` and can be run live from the **Knowledge Graph** page or directly in [AuraDB Query](https://console.neo4j.io).

---

### CQ1 — Multi-constraint siting filter *(RQ3 core)*

**Question:** Which municipalities have hybrid score > 0.6, no high Natura 2000 conflict, grid distance < 10 km, and population density < 500/km²?

```cypher
MATCH (m:Municipality)
WHERE m.hybrid_score > 0.6
  AND m.conflict_level IN ['none', 'low', 'medium']
  AND m.grid_distance_km < 10
  AND m.pop_density_km2 < 500
RETURN m.gemeente_naam      AS municipality,
       m.hybrid_score       AS hybrid_score,
       m.conflict_level     AS conflict_level,
       m.grid_distance_km   AS grid_dist_km,
       m.available_land_ha  AS land_ha
ORDER BY m.hybrid_score DESC;
```

---

### CQ2 — Contiguous low-conflict clusters *(RQ3 cluster)*

**Question:** Find chains of 3+ adjacent municipalities all with available land > 1,000 ha and conflict level ∈ {none, low}.

```cypher
MATCH path = (a:Municipality)-[:ADJACENT_TO*2..4]->(b:Municipality)
WHERE ALL(m IN nodes(path) WHERE
      m.available_land_ha > 1000
  AND m.conflict_level IN ['none', 'low'])
  AND length(path) >= 2
RETURN [m IN nodes(path) | m.gemeente_naam] AS cluster,
       length(path) + 1                      AS cluster_size,
       reduce(ha = 0.0, m IN nodes(path) | ha + m.available_land_ha) AS total_ha
ORDER BY total_ha DESC
LIMIT 20;
```

---

### CQ3 — Binding Natura 2000 constraints *(RQ2)*

**Question:** Which Natura 2000 sites most often constrain the top-20 wind municipalities?

```cypher
MATCH (m:Municipality)-[:SUITABLE_FOR]->(e:EnergyTechnology {name: 'Wind'})
WITH m ORDER BY m.wind_score DESC LIMIT 20
MATCH (c:Conflict)-[:IS_ABOUT]->(m)
MATCH (c)-[:WITH_SITE]->(n:Natura2000Site)
RETURN n.site_name           AS natura_site,
       count(m)              AS blocked_municipalities,
       avg(c.overlap_pct)    AS avg_overlap_pct
ORDER BY blocked_municipalities DESC;
```

---

### CQ4 — Province-level conflict distribution *(RQ2 summary)*

**Question:** What is the distribution of conflict levels per province?

```cypher
MATCH (m:Municipality)-[:BELONGS_TO_PROVINCE]->(p:Province)
RETURN p.naam             AS province,
       m.conflict_level   AS conflict_level,
       count(m)           AS n_municipalities,
       avg(m.hybrid_score) AS avg_hybrid_score
ORDER BY p.naam, conflict_level;
```

---

### CQ5 — Crop types in conflict-free municipalities *(RQ1, Tier 2)*

**Question:** Which crop types dominate available land in conflict-free municipalities with high hybrid potential?

> ⚠️ Requires Tier 2 parcel nodes (`python load_kg.py --parcels`).

```cypher
MATCH (m:Municipality)
WHERE m.conflict_level = 'none' AND m.hybrid_score > 0.5
MATCH (par:Parcel)-[:LOCATED_IN]->(m)
MATCH (par)-[:HAS_CROP_TYPE]->(ct:CropType)
RETURN m.gemeente_naam  AS municipality,
       ct.name          AS crop_type,
       count(par)       AS n_parcels,
       sum(par.area_ha) AS total_ha
ORDER BY municipality, total_ha DESC;
```

---

### Try them live

All five queries are pre-loaded in `competency_queries.cypher`. You can also paste them directly into the **Ask the Knowledge Graph** chat on the Map page using natural language — e.g.:

- *"Which municipalities have hybrid score above 0.6, low conflict, and grid distance under 10 km?"*
- *"Which Natura 2000 sites block the most wind municipalities?"*
- *"Show conflict level distribution grouped by province"*