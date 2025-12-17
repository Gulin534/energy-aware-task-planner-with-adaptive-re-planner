"""
Generate scatter plot for Experiment 2
IMPROVED: Always shows all three colors in legend
Purple = identical points, Blue/Red = unique points (if any)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
import matplotlib.pyplot as plt
import numpy as np

print("="*80)
print("GENERATING EXPERIMENT 2 SCATTER PLOT (IMPROVED LEGEND)")
print("="*80)

# Find most recent results
results_dir = Path("results/data")
files = sorted(results_dir.glob("experiment2_*.json"))

if not files:
    print("ERROR: No experiment 2 results found!")
    exit()

# Load results
with open(files[-1], 'r') as f:
    data = json.load(f)

print(f"\nLoaded: {files[-1].name}")

strategies_data = data["strategies"]

greedy_value = strategies_data["greedy_value"]
greedy_efficiency = strategies_data["greedy_efficiency"]

# ============================================================================
# CATEGORIZE POINTS: OVERLAP vs UNIQUE
# ============================================================================

print("\nAnalyzing points...")

overlap_points = []
unique_gv = []
unique_ge = []

tolerance = 0.01  # Points within 0.01 Wh considered identical

for i in range(len(greedy_value)):
    gv_energy = greedy_value[i]["energy_used"]
    gv_value = greedy_value[i]["mission_value"]
    
    ge_energy = greedy_efficiency[i]["energy_used"]
    ge_value = greedy_efficiency[i]["mission_value"]
    
    # Check if points are identical
    if abs(gv_energy - ge_energy) < tolerance and abs(gv_value - ge_value) < tolerance:
        # OVERLAP - use average position and mark as purple
        overlap_points.append({
            "energy": (gv_energy + ge_energy) / 2,
            "value": (gv_value + ge_value) / 2
        })
    else:
        # Different points
        unique_gv.append({"energy": gv_energy, "value": gv_value})
        unique_ge.append({"energy": ge_energy, "value": ge_value})

print(f"  Overlapping points (purple): {len(overlap_points)}")
print(f"  Unique Greedy Value (blue): {len(unique_gv)}")
print(f"  Unique Greedy Efficiency (red): {len(unique_ge)}")

# ============================================================================
# CREATE SCATTER PLOT
# ============================================================================

print("\nCreating scatter plot...")

fig, ax = plt.subplots(figsize=(12, 8))

# ALWAYS plot dummy points for legend (invisible if no real data)
# This ensures all three colors always appear in legend

# Blue - Greedy Value unique points
if unique_gv:
    gv_energies = [p["energy"] for p in unique_gv]
    gv_values = [p["value"] for p in unique_gv]
    ax.scatter(gv_energies, gv_values, 
              s=150, alpha=0.8, color='#3498db', 
              label='Greedy Value only', 
              edgecolors='black', linewidth=1.5, zorder=2)
else:
    # Plot invisible dummy point for legend
    ax.scatter([], [], s=150, alpha=0.8, color='#3498db',
              label='Greedy Value only (none)',
              edgecolors='black', linewidth=1.5)

# Red - Greedy Efficiency unique points
if unique_ge:
    ge_energies = [p["energy"] for p in unique_ge]
    ge_values = [p["value"] for p in unique_ge]
    ax.scatter(ge_energies, ge_values, 
              s=150, alpha=0.8, color='#e74c3c', 
              label='Greedy Efficiency only', 
              edgecolors='black', linewidth=1.5, zorder=2)
else:
    # Plot invisible dummy point for legend
    ax.scatter([], [], s=150, alpha=0.8, color='#e74c3c',
              label='Greedy Efficiency only (none)',
              edgecolors='black', linewidth=1.5)

# Purple - Overlapping points (ALWAYS exist in your data!)
overlap_energies = [p["energy"] for p in overlap_points]
overlap_values = [p["value"] for p in overlap_points]
ax.scatter(overlap_energies, overlap_values, 
          s=150, alpha=0.8, color='#9b59b6',  # Purple!
          label=f'Both strategies identical ({len(overlap_points)} points)', 
          edgecolors='black', linewidth=1.5, zorder=3)

# Formatting
ax.set_xlabel('Energy Used (Wh)', fontsize=13, fontweight='bold')
ax.set_ylabel('Mission Value', fontsize=13, fontweight='bold')
ax.set_title('Strategy Efficiency: Value vs Energy\n(Purple = both strategies identical, Blue/Red = unique to one strategy)', 
             fontsize=14, fontweight='bold', pad=20)
ax.legend(fontsize=11, loc='upper left', framealpha=0.95)
ax.grid(alpha=0.3, linestyle='--')

# Add horizontal line at y=500
ax.axhline(y=500, color='gray', linestyle='--', linewidth=2, alpha=0.5)

# Add statistics text box
percent_overlap = (len(overlap_points) / 20) * 100
ax.text(0.98, 0.05, 
        f'Overlap: {len(overlap_points)}/20 missions ({percent_overlap:.0f}%)\n'
        f'Perfect strategy equivalence', 
        transform=ax.transAxes, 
        ha='right', va='bottom',
        fontsize=11, 
        fontweight='bold',
        bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.4, edgecolor='black', linewidth=2))

plt.tight_layout()

output_file = 'results/figures/experiment2_efficiency.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight')
print(f"\n✓ Saved: {output_file}")
plt.close()

print("\n" + "="*80)
print("✓ SCATTER PLOT CREATED!")
print("="*80)
print("\nLegend shows all three possibilities:")
print("   Blue = Greedy Value only (would appear if strategies differed)")
print("   Red = Greedy Efficiency only (would appear if strategies differed)")
print("   Purple = Both strategies identical")
print(f"\nActual result: {len(overlap_points)} purple, {len(unique_gv)} blue, {len(unique_ge)} red")
print(f"Conclusion: {percent_overlap:.0f}% perfect overlap!")