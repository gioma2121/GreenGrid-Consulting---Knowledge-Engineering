"""
diagnose_data.py
================
Run this to surface broken values (zeros, NaNs, missing province column)
across the pipeline — before loading into Neo4j.

Usage:
    python diagnose_data.py
    python diagnose_data.py path/to/greengrid_full.gpkg
"""

import sys
import logging
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

import pandas as pd
import geopandas as gpd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

GPKG = sys.argv[1] if len(sys.argv) > 1 else "data/processed/greengrid_full.gpkg"
SCORE_COLS   = ["wind_score", "solar_score", "hybrid_score"]
RAW_COLS     = ["avg_wind_wpd", "avg_solar_pvout", "available_land_ha",
                "natura2000_overlap_pct", "pop_density_km2", "grid_distance_km"]

log.info("Reading layer='municipalities' from: %s", GPKG)
gdf = gpd.read_file(GPKG, layer="municipalities")
df  = pd.DataFrame(gdf.drop(columns="geometry"))
log.info("Loaded %d rows, %d columns: %s", len(df), len(df.columns), list(df.columns))

print()
print("=" * 70)
print(f"DIAGNOSIS  {GPKG}  [{datetime.now():%Y-%m-%d %H:%M:%S}]")
print("=" * 70)

# ── 1. Province column (gate for all Neo4j BELONGS_TO_PROVINCE edges) ────────
print("\n[1] provincie_naam column (required for Neo4j Province nodes):")
if "provincie_naam" not in df.columns:
    log.warning("MISSING provincie_naam — load_kg.py will skip ALL Province nodes")
    print("  *** ABSENT  ->  0 / %d municipalities will have BELONGS_TO_PROVINCE" % len(df))
    print("      Run src/dataset/fetch_cbs.py to populate it before re-loading Neo4j.")
else:
    matched   = df["provincie_naam"].notna()
    n_matched = matched.sum()
    unmatched = df.loc[~matched, "gemeente_naam"].tolist()
    log.info("provincie_naam: %d / %d matched", n_matched, len(df))
    print(f"  Matched: {n_matched} / {len(df)}")
    if unmatched:
        log.warning("%d municipalities have NO province → will be skipped by groupby in load_kg.py",
                    len(unmatched))
        print(f"  *** {len(unmatched)} unmatched (no BELONGS_TO_PROVINCE edge will exist):")
        for g in unmatched:
            print(f"      {g}")
    prov_counts = df["provincie_naam"].value_counts()
    print(f"  Province distribution ({len(prov_counts)} provinces):")
    for prov, count in prov_counts.items():
        print(f"      {prov:<30} {count} municipalities")

# ── 2. NaN audit ─────────────────────────────────────────────────────────────
print("\n[2] NaN counts per column:")
nan_any = False
for col in df.columns:
    n = df[col].isna().sum()
    if n > 0:
        nan_any = True
        rows = df.loc[df[col].isna(), "gemeente_naam"].tolist()
        log.warning("NaN in %-30s  %d row(s): %s", col, n, rows[:5])
        print(f"  *** {col:<30} NaN={n}  → {rows[:5]}{'...' if len(rows) > 5 else ''}")
if not nan_any:
    print("  All columns clean — no NaNs")

# ── 3. Normalization range (all-same → entire score column is 0) ──────────────
print("\n[3] Min-max normalization range check:")
for raw, score in [("avg_wind_wpd", "wind_score"), ("avg_solar_pvout", "solar_score")]:
    if raw not in df.columns:
        continue
    lo, hi = df[raw].min(), df[raw].max()
    if hi == lo:
        log.error("DEGENERATE: %s min=%.4f == max=%.4f  → %s is ALL ZEROS", raw, lo, hi, score)
        print(f"  *** DEGENERATE  {raw}: min={lo:.4f} == max={hi:.4f}  → {score} is ALL ZEROS")
    else:
        print(f"  OK  {raw}: min={lo:.4f}  max={hi:.4f}")

# ── 4. Score zeros ────────────────────────────────────────────────────────────
print("\n[4] Score = 0 (expected: exactly 1 per score from min-max floor):")
for col in SCORE_COLS:
    if col not in df.columns:
        continue
    zeros = df[df[col] == 0]
    raw_col = "avg_wind_wpd" if "wind" in col else \
              "avg_solar_pvout" if "solar" in col else None
    if len(zeros) > 1:
        log.warning("UNEXPECTED: %d zeros in %s (should be exactly 1)", len(zeros), col)
        print(f"  *** {col}: {len(zeros)} zeros  ← SUSPICIOUS, expected 1")
        for _, row in zeros.iterrows():
            raw_val = f"  raw={row[raw_col]:.4f}" if raw_col and raw_col in row else ""
            print(f"      {row['gemeente_naam']}{raw_val}")
    elif len(zeros) == 1:
        row = zeros.iloc[0]
        raw_val = f"  raw {raw_col}={row[raw_col]:.4f}" if raw_col and raw_col in row.index else ""
        print(f"  OK  {col}: 1 zero (min floor) -> {row['gemeente_naam']}{raw_val}")
    else:
        log.warning("%s has NO zeros — normalization may have shifted", col)
        print(f"  *** {col}: 0 zeros — unexpected (min-max should produce exactly one 0)")

# ── 5. Raw value zeros (not expected for wind/solar/population) ───────────────
print("\n[5] Suspicious raw zeros (not from normalization):")
suspicious = False
for col in RAW_COLS:
    if col not in df.columns:
        continue
    zeros = df[df[col] == 0]
    if len(zeros):
        suspicious = True
        log.warning("Raw zero in %-30s  %d row(s)", col, len(zeros))
        rows = zeros["gemeente_naam"].tolist()
        print(f"  *** {col:<30} zeros={len(zeros)}  → {rows}")
if not suspicious:
    print("  None — raw numeric values look clean")

# ── 6. Score distribution summary ─────────────────────────────────────────────
print("\n[6] Score distribution:")
print(df[SCORE_COLS].describe().to_string())

# ── 7. conflict_level distribution ────────────────────────────────────────────
if "conflict_level" in df.columns:
    print("\n[7] conflict_level distribution:")
    print(df["conflict_level"].value_counts().to_string())

print("\n" + "=" * 70)
log.info("Diagnosis complete")
