"""
add_provinces.py
================
Adds provincie_naam column to the municipalities layer in greengrid_full.gpkg
using the local BestuurlijkeGebieden_2025.gpkg boundary file (no internet needed).
"""

import os
import geopandas as gpd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GPKG_PATH = os.path.join(BASE_DIR, "data", "processed", "greengrid_full.gpkg")
BESTUURLIJK = os.path.join(BASE_DIR, "data", "raw", "BestuurlijkeGebieden_2025.gpkg")

print("Loading municipalities from greengrid_full.gpkg ...")
muni = gpd.read_file(GPKG_PATH, layer="municipalities")
print(f"  {len(muni)} municipalities loaded")

print("Loading province mapping from BestuurlijkeGebieden_2025.gpkg ...")
gemeenten = gpd.read_file(BESTUURLIJK, layer="gemeentegebied")[["naam", "ligt_in_provincie_naam"]]
print(f"  {len(gemeenten)} records loaded")

prov_map = dict(zip(gemeenten["naam"], gemeenten["ligt_in_provincie_naam"]))

if "provincie_naam" in muni.columns:
    muni = muni.drop(columns=["provincie_naam"])

muni["provincie_naam"] = muni["gemeente_naam"].map(prov_map)

unmatched = muni[muni["provincie_naam"].isna()]["gemeente_naam"].tolist()
print(f"\nMatched: {muni['provincie_naam'].notna().sum()}/{len(muni)}")
if unmatched:
    print(f"Unmatched ({len(unmatched)}): {unmatched}")

print(f"Provinces: {sorted(muni['provincie_naam'].dropna().unique())}")

print("\nSaving back to greengrid_full.gpkg ...")
muni.to_file(GPKG_PATH, layer="municipalities", driver="GPKG")
print("Done.")
