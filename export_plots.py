"""
export_plots.py
===============
Exports high-resolution poster plots using matplotlib (no kaleido needed).
"""

import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GPKG_PATH = os.path.join(BASE_DIR, "data", "processed", "greengrid_full.gpkg")
FIGS_DIR  = os.path.join(BASE_DIR, "figs")
os.makedirs(FIGS_DIR, exist_ok=True)

gdf = gpd.read_file(GPKG_PATH, layer="municipalities")
df  = pd.DataFrame(gdf.drop(columns="geometry"))

CONFLICT_COLORS = {"none": "#2ecc71", "low": "#f1c40f",
                   "medium": "#e67e22", "high": "#e74c3c"}

print("Generating plots...")

# ── Plot 1: Wind score vs Natura 2000 overlap (RQ2) ───────────────────────────
fig, ax = plt.subplots(figsize=(10, 7))
for level, color in CONFLICT_COLORS.items():
    sub = df[df["conflict_level"] == level]
    ax.scatter(sub["natura2000_overlap_pct"], sub["wind_score"],
               c=color, label=f"{level} ({len(sub)})",
               s=sub["available_land_ha"] / 500 + 10,
               alpha=0.7, edgecolors="white", linewidth=0.5)
ax.axvline(x=15, color="#e74c3c", linestyle="--", linewidth=1.5,
           label="Conflict threshold (15%)")
ax.set_xlabel("Natura 2000 Overlap (%)", fontsize=12)
ax.set_ylabel("Wind Score", fontsize=12)
ax.set_title("Wind Score vs. Natura 2000 Overlap\nbubble size = available land",
             fontsize=13, fontweight="bold")
ax.legend(title="Conflict Level", fontsize=10)
ax.set_facecolor("#fafafa")
fig.patch.set_facecolor("white")
plt.tight_layout()
plt.savefig(os.path.join(FIGS_DIR, "wind_conflict_scatter.png"), dpi=300)
plt.close()
print("  Saved wind_conflict_scatter.png")

# ── Plot 2: Solar score vs grid distance (RQ1) ────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 7))
for level, color in CONFLICT_COLORS.items():
    sub = df[df["conflict_level"] == level]
    ax.scatter(sub["grid_distance_km"], sub["solar_score"],
               c=color, label=f"{level} ({len(sub)})",
               s=sub["available_land_ha"] / 500 + 10,
               alpha=0.7, edgecolors="white", linewidth=0.5)
ax.set_xlabel("Grid Distance (km)", fontsize=12)
ax.set_ylabel("Solar Score", fontsize=12)
ax.set_title("Solar Score vs. Grid Distance\nbubble size = available land",
             fontsize=13, fontweight="bold")
ax.legend(title="Conflict Level", fontsize=10)
ax.set_facecolor("#fafafa")
fig.patch.set_facecolor("white")
plt.tight_layout()
plt.savefig(os.path.join(FIGS_DIR, "solar_grid_scatter.png"), dpi=300)
plt.close()
print("  Saved solar_grid_scatter.png")

# ── Plot 3: Wind vs Solar bubble (RQ3) ────────────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 7))
sc = ax.scatter(df["wind_score"], df["solar_score"],
                c=df["hybrid_score"], cmap="YlGn",
                s=df["available_land_ha"] / 500 + 10,
                alpha=0.8, edgecolors="white", linewidth=0.5)
plt.colorbar(sc, ax=ax, label="Hybrid Score")
ax.set_xlabel("Wind Score", fontsize=12)
ax.set_ylabel("Solar Score", fontsize=12)
ax.set_title("Wind vs. Solar Score — Hybrid Zone Analysis\nbubble size = available land",
             fontsize=13, fontweight="bold")
ax.set_facecolor("#fafafa")
fig.patch.set_facecolor("white")
plt.tight_layout()
plt.savefig(os.path.join(FIGS_DIR, "hybrid_bubble.png"), dpi=300)
plt.close()
print("  Saved hybrid_bubble.png")

# ── Plot 4: Conflict distribution bar (RQ2) ───────────────────────────────────
fig, ax = plt.subplots(figsize=(7, 5))
levels = ["none", "low", "medium", "high"]
counts = [len(df[df["conflict_level"] == l]) for l in levels]
colors = [CONFLICT_COLORS[l] for l in levels]
bars = ax.bar(levels, counts, color=colors, edgecolor="white", linewidth=1.5)
for bar, count in zip(bars, counts):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2,
            str(count), ha="center", va="bottom", fontsize=12, fontweight="bold")
ax.set_xlabel("Conflict Level", fontsize=12)
ax.set_ylabel("Municipalities", fontsize=12)
ax.set_title("Natura 2000 Conflict Level Distribution\n342 municipalities",
             fontsize=13, fontweight="bold")
ax.set_facecolor("#fafafa")
fig.patch.set_facecolor("white")
plt.tight_layout()
plt.savefig(os.path.join(FIGS_DIR, "conflict_distribution.png"), dpi=300)
plt.close()
print("  Saved conflict_distribution.png")

# ── Plot 5: Top 10 conflict-free bar chart (RQ3) ──────────────────────────────
top10 = df[df["conflict_flag"] == False].sort_values(
    "hybrid_score", ascending=False).head(10)
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(top10["gemeente_naam"][::-1],
               top10["hybrid_score"][::-1],
               color="#1a6b3c", edgecolor="white")
ax.set_xlabel("Hybrid Score", fontsize=12)
ax.set_title("Top 10 Conflict-Free Municipalities by Hybrid Score",
             fontsize=13, fontweight="bold")
ax.set_xlim(0, 1)
for bar, val in zip(bars, top10["hybrid_score"][::-1]):
    ax.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2,
            f"{val:.3f}", va="center", fontsize=10)
ax.set_facecolor("#fafafa")
fig.patch.set_facecolor("white")
plt.tight_layout()
plt.savefig(os.path.join(FIGS_DIR, "top10_conflict_free.png"), dpi=300)
plt.close()
print("  Saved top10_conflict_free.png")

print(f"\nAll 5 plots saved to {FIGS_DIR}")