# GreenGrid — Final Report Audit Checklist
> Cross-reference between the submitted intermediate report (`knowledge_eng_project-3.pdf`) and the current codebase/dashboard state as of June 15 2026.  
> Legend: ✅ Matches report · 🔄 Changed/upgraded from report · ❌ Reported but missing · ➕ In code but not in report

---

## 1. Dataset & Knowledge Graph — Keep As-Is

| Item | Status | Notes |
|---|---|---|
| 342 Dutch municipalities as primary unit | ✅ | Confirmed in data |
| 12 Province nodes | ✅ | `provincie_naam` column populated via `add_provinces.py` |
| 209 Natura 2000 sites | ✅ | Used in overlap calculations |
| ~20,000 GridSegment nodes | ✅ | Fetched via OSM Overpass API (`fetch_grid.py`) |
| ~950 Conflict nodes (reified, overlap ≥ 15%) | ✅ | In KG |
| 4 ConflictLevel singletons (none/low/medium/high) | ✅ | |
| 3 EnergyTechnology singletons (Wind/Solar/Hybrid) | ✅ | |
| 3 CropType nodes (BL, GL, OV) | ✅ | |
| ADJACENT_TO edges (~1,800) | ✅ | Used in KG page |
| NEAR_TO edges (~3,420) | ✅ | In KG |
| OVERLAPS_WITH edges (~1,200) | ✅ | |
| NEAREST_GRID_SEGMENT (342 edges) | ✅ | |
| SUITABLE_FOR (1,026 edges) | ✅ | Visualized in KG page |
| BELONGS_TO_PROVINCE (342 edges) | ✅ | Shown in KG page |
| Conflict classification thresholds (low 15–40%, medium 40–70%, high >70%) | ✅ | |
| Min-max normalisation [0,1] for wind/solar scores | ✅ | |
| Hybrid score = arithmetic mean of wind + solar | ✅ | |
| Raw data preserved in `data/raw/` | ✅ | |
| `greengrid_full.gpkg` as integration output | ✅ | |
| Property Graph (Neo4j) over RDF choice — justification | ✅ | Keep argument in report |
| Reification pattern for Conflict node | ✅ | Keep in report |
| SUBCLASS_OF taxonomy (CropType → LandUseCategory) | ✅ | Keep in report |
| Singleton node pattern (ConflictLevel, EnergyTechnology) | ✅ | Keep in report |
| 5 Competency Questions (CQ1–CQ5) | ✅ | All implemented in `competency_queries.cypher` |
| NL→Cypher pipeline (DeepSeek + schema injection + few-shot + retry loop) | ✅ | `nl_cypher.py` |
| Solar irradiance near-uniform caveat (range 2.754–3.065, σ=0.064) | ✅ | Important limitation to keep |
| 3 municipalities with NaN solar PV (filled with 0.0) | ✅ | |
| Tier 2 parcel load (1.29M Parcel nodes, optional) | ✅ | |

---

## 2. Dashboard — Page 1: Siting Map (`home.py`)

| Item | Status | Notes |
|---|---|---|
| Choropleth map of Netherlands (Mapbox/OSM) | ✅ | |
| 5 colour-by options: hybrid, wind, solar, grid distance, land | ✅ | |
| Conflict level checklist filter | ✅ | |
| Min available land slider | ✅ | |
| Max grid distance slider | ✅ | |
| Max population density slider | ✅ | |
| Municipality count badge (N / 342) | ✅ | |
| NL→Cypher chat drawer (collapsible) | ✅ | |
| "View Cypher" expandable block on query result | ➕ | Not described in report — add to report |
| Province border toggle (Yes/No radio) | ➕ | Not mentioned in report — add to report |
| Hover shows all key attributes including `provincie_naam` | ➕ | Not described in report — mention |

---

## 3. Dashboard — Page 2: Analytics (`analytics.py`)

### What the report said:
> *"KPI summary cards, bar charts of top municipalities by wind/solar/hybrid score, province-level summaries, and a conflict distribution chart"*

### What is actually implemented (much richer):

#### Global filter panel & KPIs — matches report
| Item | Status | Notes |
|---|---|---|
| KPI cards (total, conflict-free %, avg land, avg grid dist) | ✅ | |
| Conflict level checklist filter | ✅ | |
| Min land / max grid / max density sliders | ✅ | |
| 3-tab structure (RQ1 / RQ2 / RQ3) | ➕ | Report didn't describe tabs explicitly — update report |

#### Tab RQ1 — Solar Potential
| Item | Status | Notes |
|---|---|---|
| Top 20 municipalities bar chart (solar siting score) | ✅ | |
| Scatter: Solar Score vs Grid Distance, bubble=land, color=conflict | ✅ | **50/50 split fixed** |
| Full sortable/filterable municipality table | ✅ | |
| `solar_siting_score` composite = 0.5×solar + 0.3×(1−grid_norm) + 0.2×land_clip | ➕ | Not described in report — document the formula |

#### Tab RQ2 — Wind Suitability
| Item | Status | Notes |
|---|---|---|
| Scatter: Wind Score vs Natura 2000 Overlap, 15% threshold vline | ✅ | |
| Full sortable/filterable municipality table | ✅ | |
| ~~Conflict Level Distribution bar chart~~ | ❌ | **Removed** — replaced by treemap below |
| **Treemap: Province → Municipality, size=land, color=wind score** | 🔄 | **New** — replaces the old conflict bar chart. Much more informative for RQ2. Update report to describe this. Color scale fixed to [0,1]. Hover shows wind score, land, Natura 2000 %, conflict level. Drill-down into provinces natively. |

#### Tab RQ3 — Hybrid Zones
| Item | Status | Notes |
|---|---|---|
| Bubble chart: Wind vs Solar Score, size=land, color=conflict level | 🔄 | **Upgraded** — was using continuous hybrid_score colorbar + shape symbols (causing legend overlap bug). Now uses discrete conflict color map. Fixed. |
| ~~Parallel coordinates (Top 20 multi-dimensional)~~ | ❌ | **Removed** — replaced by radar chart below |
| **Radar/Spider chart with 4 interactive municipality selectors** | 🔄 | **New** — 6 axes: Wind, Solar, Land (normalised), Grid Proximity (inverted), Low Density (inverted), Hybrid. Dropdowns A/B/C/D pre-filled with top 4 from filtered set. Color-coded slots matching traces. Closed polygon explicitly. Update report to describe this. |
| Full sortable/filterable municipality table | ✅ | |

---

## 4. Dashboard — Page 3: Knowledge Graph Explorer (`kg.py`)

| Item | Status | Notes |
|---|---|---|
| Dash Cytoscape interactive graph | ✅ | |
| Top-N municipalities by hybrid score (slider 10–50, default 25) | ✅ | |
| ADJACENT_TO edges between displayed municipalities | ✅ | |
| Natura 2000 sites with >25% overlap shown as diamond nodes | ✅ | |
| EnergyTechnology singletons as hexagon nodes | ✅ | |
| Province nodes as round-rectangle nodes | ✅ | |
| SUITABLE_FOR edges (score > 0.65, top-15 municipalities) | ✅ | |
| BELONGS_TO_PROVINCE edges | ✅ | |
| Click-to-inspect node detail side panel | ✅ | |
| Color coding by conflict level (node color) | ✅ | |
| Reload button | ✅ | |
| Legend bar (conflict colors, Natura2000, EnergyTech, Province) | ✅ | |
| ~~Second NL→Cypher chat panel on KG page~~ | ❌ | **Report mentions this** (*"A second nl_cypher chat panel allows the user to query the graph in natural language"*) but it is **not implemented** in `kg.py`. Either implement it or remove the claim from the report. |

---

## 5. Data Pipeline — Keep or Update

| Item | Status | Notes |
|---|---|---|
| `greengrid_analysis.py` — CRS harmonisation, zonal stats, Natura2000 intersection, scoring | ✅ | |
| `fetch_grid.py` — OSM Overpass API, nearest grid distance | ✅ | |
| `fetch_cbs.py` — CBS OData API population density + PDOK WFS province join | ✅ | |
| `load_kg.py` — builds and loads Neo4j graph | ✅ | |
| `add_provinces.py` — joins `provincie_naam` to municipalities layer | ➕ | Not described in report as a separate script — mention it |
| `greengrid_full.gpkg` committed to repository | ❌ | Report says *"not yet, we have to do it"* — **do this before submission** |
| "TO FIX" tag in data exchange section of report | ❌ | Remove this marker and write the final text |

---

## 6. Report Sections — Specific Fixes Needed

### Section 4 — Data Transformation and Presentation
- [ ] Remove the **"TO FIX"** placeholder in the data exchange paragraph
- [ ] Confirm `greengrid_full.gpkg` is pushed to the repo, then update the sentence that says *"not yet, we have to do it"*
- [ ] Update the analytics page description: replace the generic *"bar charts + conflict distribution chart"* with the actual tab structure and the new visualizations (treemap, radar, bubble chart)
- [ ] Document the `solar_siting_score` composite formula (0.5×solar + 0.3×(1−grid_norm) + 0.2×land_clip) — it is computed in `analytics.py` but never mentioned in the report

### Section 7 — Knowledge Graph Description and Solution
- [ ] Either implement the NL→Cypher chat panel on the KG page, or remove the claim that it exists there
- [ ] Add the province border toggle and "View Cypher" collapsible block to the dashboard feature list
- [ ] Update the Interactive Dashboard subsection to reflect the current 3-tab analytics layout and the new RQ2/RQ3 visualizations

### Section 8 — Other Important Aspects
- [ ] The `add_provinces.py` script is worth mentioning alongside the four pipeline scripts — it was added after the report and is required for the treemap and the province column in the KG

---

## 7. Quick-Fix Checklist Before Submission

- [ ] Push `greengrid_full.gpkg` to GitHub (`data/processed/`)
- [ ] Remove `"TO FIX"` tag from Section 4
- [ ] Remove or implement the KG-page NL→Cypher chat
- [ ] Update Section 7 dashboard description to match actual implementation
- [ ] Add `solar_siting_score` formula documentation somewhere in Section 4 or 7
- [ ] Add `add_provinces.py` to the pipeline script list
- [ ] Add province border toggle and "View Cypher" block to dashboard description (minor but honest)
- [ ] Double-check all 5 CQ Cypher queries still run correctly against live Neo4j instance
- [ ] Confirm Tier 2 parcel load still works (`load_kg.py --parcels`)
