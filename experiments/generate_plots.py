"""
Generate pretty graphs from experimental results
"""

import json
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

print("="*80)
print("GENERATING PLOTS")
print("="*80)

# Find the most recent results file
results_dir = Path("results/data")
files = sorted(results_dir.glob("experiment1_*.json"))

if not files:
    print("ERROR: No results found!")
    print("Run 'python experiments/run_all_experiments.py' first")
    exit()

# Load the results
with open(files[-1], 'r') as f:
    data = json.load(f)

print(f"\nLoaded results from: {files[-1].name}")

adaptive = data["adaptive"]
non_adaptive = data["non_adaptive"]

# ============================================================================
# PLOT 1: BAR CHART COMPARISON
# ============================================================================

print("\nCreating Plot 1: Comparison bar chart...")

fig, axes = plt.subplots(1, 3, figsize=(15, 5))

metrics = ["tasks_completed", "mission_value", "energy_used"]
labels = ["Tasks Completed", "Mission Value", "Energy Used (Wh)"]
colors = ['#3498db', '#e74c3c']

for idx, (metric, label) in enumerate(zip(metrics, labels)):
    ax = axes[idx]
    
    # Get data
    adapt_data = [d[metric] for d in adaptive]
    non_adapt_data = [d[metric] for d in non_adaptive]
    
    # Calculate means and standard deviations
    means = [np.mean(adapt_data), np.mean(non_adapt_data)]
    stds = [np.std(adapt_data), np.std(non_adapt_data)]
    
    # Create bar chart
    x = [0, 1]
    bars = ax.bar(x, means, yerr=stds, capsize=5, 
                  color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)
    
    # Labels
    ax.set_xticks(x)
    ax.set_xticklabels(['Adaptive\nReplanning', 'Fixed\nPlan'], fontsize=11)
    ax.set_ylabel(label, fontsize=12, fontweight='bold')
    ax.set_title(label, fontsize=13, fontweight='bold')
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    # Add value labels on bars
    for i, (mean, std) in enumerate(zip(means, stds)):
        ax.text(i, mean + std + max(means)*0.02, f'{mean:.1f}', 
               ha='center', va='bottom', fontweight='bold', fontsize=11)

plt.suptitle('Adaptive vs Non-Adaptive Planning Performance', 
             fontsize=16, fontweight='bold', y=1.02)
plt.tight_layout()

# Save
output_file = 'results/figures/experiment1_comparison.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight')
print(f"  ✓ Saved: {output_file}")
plt.close()

# ============================================================================
# PLOT 2: SUCCESS RATE
# ============================================================================

print("\nCreating Plot 2: Success rate chart...")

fig, ax = plt.subplots(figsize=(8, 6))

# Count successful missions (completed >= 3 tasks)
adapt_success = sum(1 for d in adaptive if d["tasks_completed"] >= 3)
non_adapt_success = sum(1 for d in non_adaptive if d["tasks_completed"] >= 3)

success_rates = [
    adapt_success / len(adaptive) * 100,
    non_adapt_success / len(non_adaptive) * 100
]

# Create bar chart
bars = ax.bar(['Adaptive\nReplanning', 'Fixed\nPlan'], success_rates,
              color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)

ax.set_ylabel('Success Rate (%)', fontsize=12, fontweight='bold')
ax.set_title('Mission Success Rate\n(≥3 tasks completed)', fontsize=14, fontweight='bold')
ax.set_ylim([0, 110])
ax.grid(axis='y', alpha=0.3, linestyle='--')

# Add value labels
for i, rate in enumerate(success_rates):
    ax.text(i, rate + 3, f'{rate:.0f}%', 
           ha='center', va='bottom', fontweight='bold', fontsize=14)

plt.tight_layout()

output_file = 'results/figures/experiment1_success_rate.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight')
print(f"  ✓ Saved: {output_file}")
plt.close()

# ============================================================================
# PLOT 3: BOX PLOT
# ============================================================================

print("\nCreating Plot 3: Distribution box plot...")

fig, ax = plt.subplots(figsize=(8, 6))

adapt_tasks = [d["tasks_completed"] for d in adaptive]
non_adapt_tasks = [d["tasks_completed"] for d in non_adaptive]

bp = ax.boxplot([adapt_tasks, non_adapt_tasks],
                labels=['Adaptive\nReplanning', 'Fixed\nPlan'],
                patch_artist=True,
                widths=0.6)

# Color the boxes
for patch, color in zip(bp['boxes'], colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.7)

ax.set_ylabel('Tasks Completed', fontsize=12, fontweight='bold')
ax.set_title('Task Completion Distribution', fontsize=14, fontweight='bold')
ax.grid(axis='y', alpha=0.3, linestyle='--')

plt.tight_layout()

output_file = 'results/figures/experiment1_distribution.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight')
print(f"  ✓ Saved: {output_file}")
plt.close()

print("\n" + "="*80)
print("✓ ALL PLOTS CREATED!")
print("="*80)
print("\nGenerated files:")
print("  - results/figures/experiment1_comparison.png")
print("  - results/figures/experiment1_success_rate.png")
print("  - results/figures/experiment1_distribution.png")
print("\nOpen these files to see your results!")