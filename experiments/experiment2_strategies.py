"""
Experiment 2: Compare different planning strategies
Tests: Greedy Value vs Greedy Efficiency (2 distinct strategies)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
import random
import time
import numpy as np
from datetime import datetime
from simulation.mission_executor import MissionExecutor

print("="*80)
print("EXPERIMENT 2: PLANNING STRATEGY COMPARISON")
print("="*80)

NUM_MISSIONS = 20  # 20 missions per strategy
strategies = ["greedy_value", "greedy_efficiency"]

print(f"\nWill run {NUM_MISSIONS} missions for each of {len(strategies)} strategies")
print(f"Total: {NUM_MISSIONS * len(strategies)} missions")
print(f"Estimated time: ~{NUM_MISSIONS * len(strategies) * 2} minutes")
print("\nStrategies to test:")
print("  1. greedy_value      - Selects highest value task (considers priority)")
print("  2. greedy_efficiency - Selects best value-to-energy ratio")
input("\nPress ENTER to start...")

all_results = {}

for strategy in strategies:
    print(f"\n{'='*80}")
    print(f"TESTING STRATEGY: {strategy.upper()}")
    print(f"{'='*80}")
    
    strategy_results = []
    
    for i in range(NUM_MISSIONS):
        print(f"  Mission {i+1}/{NUM_MISSIONS}...", end=" ")
        
        # Set random seed
        random.seed(100 + i)
        
        # Create executor and run mission
        executor = MissionExecutor()
        
        # Time the execution
        start_time = time.time()
        result = executor.run_mission(strategy=strategy, verbose=False, max_replans=5)
        computation_time = time.time() - start_time
        
        # Save results
        strategy_results.append({
            "mission_number": i + 1,
            "tasks_completed": len(result["tasks"]),
            "mission_value": result["value"],
            "energy_used": result["energy_used"],
            "replans": result["replans"],
            "computation_time": computation_time
        })
        
        print(f"Done! (Tasks: {len(result['tasks'])}, Value: {result['value']:.0f}, Time: {computation_time:.3f}s)")
    
    all_results[strategy] = strategy_results

# Save results
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
filename = f"results/data/experiment2_{timestamp}.json"

with open(filename, 'w') as f:
    json.dump({
        "strategies": all_results,
        "num_missions": NUM_MISSIONS,
        "timestamp": timestamp
    }, f, indent=2)

print(f"\n✓ Results saved to: {filename}")

# ============================================================================
# PRINT SUMMARY
# ============================================================================

print("\n" + "="*80)
print("EXPERIMENT 2 SUMMARY")
print("="*80)

print(f"\n{'Strategy':<20} {'Tasks':<15} {'Value':<15} {'Energy (Wh)':<15} {'Time (s)':<15}")
print("-"*80)

for strategy in strategies:
    data = all_results[strategy]
    
    tasks = [d["tasks_completed"] for d in data]
    values = [d["mission_value"] for d in data]
    energy = [d["energy_used"] for d in data]
    times = [d["computation_time"] for d in data]
    
    print(f"{strategy:<20} {np.mean(tasks):<15.2f} {np.mean(values):<15.1f} {np.mean(energy):<15.1f} {np.mean(times):<15.3f}")

print("="*80)
print("\n✓ EXPERIMENT 2 COMPLETE!")
print("\nNext step: Run 'python experiments/generate_plots_exp2.py' to create graphs")