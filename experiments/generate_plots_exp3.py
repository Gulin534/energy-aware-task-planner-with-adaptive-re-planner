"""
Generate plots for Experiment 3: Robustness Analysis
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
import matplotlib.pyplot as plt
import numpy as np

print("="*80)
print("GENERATING EXPERIMENT 3 PLOTS")
print("="*80)

# Load results
results_dir = Path("results/data")
files = sorted(results_dir.glob("experiment3_*.json"))

if not files:
    print("ERROR: No experiment 3 results found!")
    exit()

with open(files[-1], 'r') as f:
    data = json.load(f)

print(f"\nLoaded: {files[-1].name}")

uncertainty_data = data["uncertainty_levels"]
uncertainty_levels = data["levels"]

# ============================================================================
# PLOT 1: PERFORMANCE VS UNCERTAINTY
# ============================================================================

print("\nCreating Plot 1: Performance vs uncertainty...")

fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Extract data
unc_labels = [f"±{int(u*100)}%" for u in uncertainty_levels]
tasks_means = []
tasks_stds = []
values_means = []
values_stds = []
replans_means = []
replans_stds = []
success_rates = []

for uncertainty in uncertainty_levels:
    key = f"uncertainty_{int(uncertainty*100)}"
    missions = uncertainty_data[key]
    
    tasks = [m["tasks_completed"] for m in missions]
    values = [m["mission_value"] for m in missions]
    replans = [m["replans"] for m in missions]
    success = sum(1 for m in missions if m["success"]) / len(missions) * 100
    
    tasks_means.append(np.mean(tasks))
    tasks_stds.append(np.std(tasks))
    values_means.append(np.mean(values))
    values_stds.append(np.std(values))
    replans_means.append(np.mean(replans))
    replans_stds.append(np.std(replans))
    success_rates.append(success)

# Plot 1: Tasks Completed
ax = axes[0, 0]
ax.errorbar(unc_labels, tasks_means, yerr=tasks_stds, marker='o', linewidth=2, 
           markersize=8, capsize=5, color='#3498db')
ax.set_ylabel('Tasks Completed', fontsize=11, fontweight='bold')
ax.set_title('Tasks Completed vs Uncertainty', fontsize=12, fontweight='bold')
ax.grid(alpha=0.3, linestyle='--')

# Plot 2: Mission Value
ax = axes[0, 1]
ax.errorbar(unc_labels, values_means, yerr=values_stds, marker='s', linewidth=2,
           markersize=8, capsize=5, color='#e74c3c')
ax.set_ylabel('Mission Value', fontsize=11, fontweight='bold')
ax.set_title('Mission Value vs Uncertainty', fontsize=12, fontweight='bold')
ax.grid(alpha=0.3, linestyle='--')

# Plot 3: Replans
ax = axes[1, 0]
ax.errorbar(unc_labels, replans_means, yerr=replans_stds, marker='^', linewidth=2,
           markersize=8, capsize=5, color='#2ecc71')
ax.set_ylabel('Number of Replans', fontsize=11, fontweight='bold')
ax.set_xlabel('Uncertainty Level', fontsize=11, fontweight='bold')
ax.set_title('Replanning Frequency vs Uncertainty', fontsize=12, fontweight='bold')
ax.grid(alpha=0.3, linestyle='--')

# Plot 4: Success Rate
ax = axes[1, 1]
ax.plot(unc_labels, success_rates, marker='D', linewidth=2, markersize=8, color='#9b59b6')
ax.set_ylabel('Success Rate (%)', fontsize=11, fontweight='bold')
ax.set_xlabel('Uncertainty Level', fontsize=11, fontweight='bold')
ax.set_title('Mission Success Rate vs Uncertainty', fontsize=12, fontweight='bold')
ax.set_ylim([0, 105])
ax.grid(alpha=0.3, linestyle='--')

plt.suptitle('System Robustness Under Varying Uncertainty', fontsize=16, fontweight='bold')
plt.tight_layout()

output_file = 'results/figures/experiment3_robustness.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight')
print(f"  ✓ Saved: {output_file}")
plt.close()

# ============================================================================
# PLOT 2: TASK DISTRIBUTION HEATMAP
# ============================================================================

print("\nCreating Plot 2: Distribution comparison...")

fig, ax = plt.subplots(figsize=(10, 6))

# Create violin plot
task_distributions = []
for uncertainty in uncertainty_levels:
    key = f"uncertainty_{int(uncertainty*100)}"
    tasks = [m["tasks_completed"] for m in uncertainty_data[key]]
    task_distributions.append(tasks)

parts = ax.violinplot(task_distributions, positions=range(len(unc_labels)),
                      showmeans=True, showmedians=True)

for pc in parts['bodies']:
    pc.set_facecolor('#3498db')
    pc.set_alpha(0.7)

ax.set_xticks(range(len(unc_labels)))
ax.set_xticklabels(unc_labels)
ax.set_ylabel('Tasks Completed', fontsize=12, fontweight='bold')
ax.set_xlabel('Uncertainty Level', fontsize=12, fontweight='bold')
ax.set_title('Task Completion Distribution Across Uncertainty Levels', fontsize=14, fontweight='bold')
ax.grid(axis='y', alpha=0.3, linestyle='--')

output_file = 'results/figures/experiment3_distribution.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight')
print(f"  ✓ Saved: {output_file}")
plt.close()

print("\n" + "="*80)
print("✓ ALL EXPERIMENT 3 PLOTS CREATED!")
print("="*80)
print("\nGenerated files:")
print("  - results/figures/experiment3_robustness.png")
print("  - results/figures/experiment3_distribution.png")