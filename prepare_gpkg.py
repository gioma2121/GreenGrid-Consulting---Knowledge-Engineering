"""
prepare_gpkg.py
===============
Bootstraps greengrid_full.gpkg from the existing greengrid_scores.gpkg.
Adds conflict_level derived from natura2000_overlap_pct, then adds
placeholder columns for grid_distance_km and pop_density_km2 so the
app can start. Run fetch_grid.py and fetch_cbs.py afterwards to fill
in real values.
"""

import os
import geopandas as gpd
import pandas as pd

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
SRC_GPKG   = os.path.join(BASE_DIR, "data", "processed", "greengrid_scores.gpkg")
DEST_GPKG  = os.path.join(BASE_DIR, "greengrid_full.gpkg")

print(f"[1/3] Reading {SRC_GPKG} ...")
gdf = gpd.read_file(SRC_GPKG, layer="greengrid_scores")
print(f"  {len(gdf)} municipalities, CRS: {gdf.crs}")
print(f"  Columns: {list(gdf.columns)}")

# ── Derive conflict_level from natura2000_overlap_pct ────────────────────────
print("[2/3] Deriving conflict_level from natura2000_overlap_pct ...")

def _conflict_level(pct):
    if pd.isna(pct) or pct < 15:
        return "none"
    elif pct < 40:
        return "low"
    elif pct < 70:
        return "medium"
    else:
        return "high"

gdf["conflict_level"] = gdf["natura2000_overlap_pct"].apply(_conflict_level)
print(gdf["conflict_level"].value_counts().to_string())

# ── Placeholder columns (filled in by fetch_grid.py / fetch_cbs.py) ─────────
if "grid_distance_km" not in gdf.columns:
    gdf["grid_distance_km"] = 0.0
    print("  Added placeholder grid_distance_km = 0.0")

if "pop_density_km2" not in gdf.columns:
    gdf["pop_density_km2"] = 0.0
    print("  Added placeholder pop_density_km2 = 0.0")

if "population" not in gdf.columns:
    gdf["population"] = 0
    print("  Added placeholder population = 0")

# ── Save as municipalities layer in greengrid_full.gpkg ─────────────────────
print(f"[3/3] Writing municipalities layer to {DEST_GPKG} ...")
gdf.to_file(DEST_GPKG, layer="municipalities", driver="GPKG")
print("Done.")
print()
print("Next steps to fill in real values:")
print("  python fetch_grid.py   (fetches power lines from OSM → grid_distance_km)")
print("  python fetch_cbs.py    (fetches CBS population stats → pop_density_km2)")
