import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))


"""
Automated experiment runner for thesis.
This runs all your experiments automatically and saves results.
"""

import json
import random
from datetime import datetime
from simulation.mission_executor import MissionExecutor
import numpy as np

print("="*80)
print("AUTOMATED EXPERIMENT RUNNER")
print("="*80)

# How many missions to run (start with 5 for testing, change to 30 later)
NUM_MISSIONS = 20

print(f"\nWill run {NUM_MISSIONS} missions for each experiment")
print(f"This will take approximately {NUM_MISSIONS * 2} minutes")
input("\nPress ENTER to start...")

# ============================================================================
# EXPERIMENT 1: ADAPTIVE VS NON-ADAPTIVE 
# ============================================================================

print("\n" + "="*80)
print("EXPERIMENT 1: ADAPTIVE vs NON-ADAPTIVE PLANNING")
print("="*80)

results_adaptive = []
results_nonadaptive = []

# Part A: Run missions WITH adaptive replanning
print("\n--- Part A: Running ADAPTIVE missions ---")
for i in range(NUM_MISSIONS):
    print(f"  Mission {i+1}/{NUM_MISSIONS}...", end=" ")
    
    # Set random seed for reproducibility
    random.seed(42 + i)
    
    # Create executor and run mission
    executor = MissionExecutor()
    result = executor.run_mission(verbose=False, max_replans=5)
    
    # Save results
    results_adaptive.append({
        "mission_number": i + 1,
        "tasks_completed": len(result["tasks"]),
        "mission_value": result["value"],
        "energy_used": result["energy_used"],
        "replans": result["replans"]
    })
    
    print(f"Done! (Tasks: {len(result['tasks'])}, Value: {result['value']:.0f})")

# Part B: Run missions WITHOUT adaptive replanning
print("\n--- Part B: Running NON-ADAPTIVE missions ---")

from simulation.rov_simulator import BlueROV2Simulator
from planner.decision_tree import EnergyPlanner
from planner.tree_builder import ImprovedTreeBuilder

for i in range(NUM_MISSIONS):
    print(f"  Mission {i+1}/{NUM_MISSIONS}...", end=" ")
    
    # Same random seed for fair comparison
    random.seed(42 + i)
    
    # Create executor
    executor = MissionExecutor()
    
    # Get initial plan (but don't replan!)
    planner = EnergyPlanner(100, executor.lookup)
    builder = ImprovedTreeBuilder(planner)
    plan = builder.find_optimal_plan(100)
    
    # Execute plan WITHOUT replanning
    completed_tasks = []
    total_value = 0
    total_energy = 0
    
    for task_name, _ in plan.path:
        task_data = executor.lookup[task_name]
        
        # Simulate the task
        result = executor.simulator.simulate_task(
            task_name=task_name,
            duration=task_data["duration"],
            modules_used=task_data["modules_used"],
            distance=task_data.get("distance", 0),
            depth_change=task_data.get("depth_change", 0)
        )
        
        # If task failed, stop
        if not result["success"]:
            break
        
        # Task succeeded
        completed_tasks.append(task_name)
        total_value += planner.tasks[task_name].value
        total_energy += result["actual_energy_wh"]
    
    # Save results
    results_nonadaptive.append({
        "mission_number": i + 1,
        "tasks_completed": len(completed_tasks),
        "mission_value": total_value,
        "energy_used": total_energy,
        "replans": 0
    })
    
    print(f"Done! (Tasks: {len(completed_tasks)}, Value: {total_value:.0f})")

# Save all results to a file
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
filename = f"results/data/experiment1_{timestamp}.json"

all_results = {
    "adaptive": results_adaptive,
    "non_adaptive": results_nonadaptive,
    "num_missions": NUM_MISSIONS,
    "timestamp": timestamp
}

with open(filename, 'w') as f:
    json.dump(all_results, f, indent=2)

print(f"\n✓ Results saved to: {filename}")

# ============================================================================
# PRINT SUMMARY
# ============================================================================

print("\n" + "="*80)
print("EXPERIMENT 1 SUMMARY")
print("="*80)

# Calculate averages
adapt_tasks = [r["tasks_completed"] for r in results_adaptive]
nonadapt_tasks = [r["tasks_completed"] for r in results_nonadaptive]

adapt_value = [r["mission_value"] for r in results_adaptive]
nonadapt_value = [r["mission_value"] for r in results_nonadaptive]

adapt_energy = [r["energy_used"] for r in results_adaptive]
nonadapt_energy = [r["energy_used"] for r in results_nonadaptive]

print(f"\n{'Metric':<25} {'Adaptive':<20} {'Non-Adaptive':<20} {'Improvement':<15}")
print("-"*80)

# Tasks
avg_adapt_tasks = np.mean(adapt_tasks)
avg_nonadapt_tasks = np.mean(nonadapt_tasks)
improvement_tasks = ((avg_adapt_tasks - avg_nonadapt_tasks) / avg_nonadapt_tasks * 100) if avg_nonadapt_tasks > 0 else 0
print(f"{'Tasks Completed':<25} {avg_adapt_tasks:<20.2f} {avg_nonadapt_tasks:<20.2f} {improvement_tasks:>+6.1f}%")

# Value
avg_adapt_value = np.mean(adapt_value)
avg_nonadapt_value = np.mean(nonadapt_value)
improvement_value = ((avg_adapt_value - avg_nonadapt_value) / avg_nonadapt_value * 100) if avg_nonadapt_value > 0 else 0
print(f"{'Mission Value':<25} {avg_adapt_value:<20.1f} {avg_nonadapt_value:<20.1f} {improvement_value:>+6.1f}%")

# Energy
avg_adapt_energy = np.mean(adapt_energy)
avg_nonadapt_energy = np.mean(nonadapt_energy)
print(f"{'Energy Used (Wh)':<25} {avg_adapt_energy:<20.1f} {avg_nonadapt_energy:<20.1f}")

print("="*80)
print("\n✓ ALL EXPERIMENTS COMPLETE!")
print(f"✓ Results saved in: results/data/")
print("\nNext step: Run 'python experiments/generate_plots.py' to create graphs")