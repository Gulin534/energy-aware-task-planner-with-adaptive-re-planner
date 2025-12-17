"""
Mission executor with PROPERLY fixed replan counter and return-to-base logic.
"""

from simulation.lookup_loader import load_lookup_table
from simulation.rov_simulator import BlueROV2Simulator, EnergyPredictor
from planner.decision_tree import EnergyPlanner
from planner.tree_builder import ImprovedTreeBuilder

class MissionExecutor:
    """Execute missions with the integrated simulator"""
    
    def __init__(self, lookup_path="data/lookup_table.csv", uncertainty=0.15):
        self.lookup = load_lookup_table(lookup_path)
        self.simulator = BlueROV2Simulator(battery_capacity_wh=266.0, uncertainty_level=uncertainty)
        self.predictor = EnergyPredictor()
        self.mission_log = []
        self.uncertainty = uncertainty
        
    def run_mission(self, strategy="greedy_value", max_replans=5, verbose=True):
        """
        Run a complete adaptive mission.
        
        max_replans: Maximum number of replanning operations (NOT including initial plan)
                     e.g., max_replans=6 means: Initial + Replan #1-6 = 7 total plans
        """
        
        if verbose:
            print(f"\n{'='*80}")
            print(f"STARTING MISSION - Strategy: {strategy}")
            print(f"{'='*80}")
            print(f"Initial Energy: {self.simulator.get_energy_level_wh():.1f} Wh")
            print(f"Max replans allowed: {max_replans}")
        
        completed_tasks = []
        total_value = 0.0
        replan_count = 0  # Counts actual replans (NOT including initial plan)
        planning_iteration = 0  # Total planning operations (including initial)
        
        # Main mission loop
        # Continue until: (1) replan limit hit, (2) no more tasks, (3) battery critical
        while True:
            energy_pct = self.simulator.get_energy_level_percentage()
            
            # Check battery critical
            if energy_pct < 15:
                if verbose:
                    print(f"\n  Battery critical ({energy_pct:.1f}%) - Mission abort")
                break
            
            # Generate plan for current energy state
            planner = EnergyPlanner(
                initial_energy=int(energy_pct),
                lookup_table=self.lookup,
                safety_margin=0.15,
                max_mission_duration=120 
            )
            
            builder = ImprovedTreeBuilder(planner)
            plan = builder.find_optimal_plan(int(energy_pct), max_depth=20)
            
            if not plan.path:
                if verbose:
                    print(f"\n✓ No more tasks available - Mission complete")
                break
            
            # Print plan info
            if verbose:
                if planning_iteration == 0:
                    print(f"\nInitial Plan: {[t[0] for t in plan.path]}")
                else:
                    print(f"\n Replan #{replan_count}")
                    print(f"   Energy: {energy_pct:.1f}%")
                    print(f"   New Plan: {[t[0] for t in plan.path]}")
            
            planning_iteration += 1
            
            # Execute tasks from current plan
            need_replan = False
            
            for task_name, predicted_cost in plan.path:
                # Skip non-repeatable tasks already done
                if task_name in completed_tasks and not planner.tasks[task_name].repeatable:
                    if verbose:
                        print(f"\n   (Skipping {task_name} - already completed)")
                    continue
                
                task_data = self.lookup[task_name]
                
                # Simulate task execution
                result = self.simulator.simulate_task(
                    task_name=task_name,
                    duration=task_data["duration"],
                    modules_used=task_data["modules_used"],
                    distance=task_data.get("distance", 0),
                    depth_change=task_data.get("depth_change", 0)
                )
                
                if not result["success"]:
                    if verbose:
                        print(f"\n Task '{task_name}' failed: {result['error']}")
                    need_replan = False  # Can't continue, exit mission
                    break
                
                # Task succeeded!
                completed_tasks.append(task_name)
                task_value = planner.tasks[task_name].value
                total_value += task_value
                
                actual_wh = result["actual_energy_wh"]
                predicted_wh = (predicted_cost / 100) * self.simulator.initial_capacity
                self.predictor.record_actual_consumption(task_name, predicted_wh, actual_wh)
                
                if verbose:
                    print(f"\n✓ {task_name}")
                    print(f"  Predicted: {predicted_cost}% = {predicted_wh:.1f} Wh")
                    print(f"  Actual: {actual_wh:.1f} Wh")
                    print(f"  Remaining: {result['remaining_percentage']:.1f}%")
                    print(f"  Value: +{task_value:.0f}")
                
                # Check for energy prediction deviation
                deviation = abs(actual_wh - predicted_wh) / predicted_wh if predicted_wh > 0 else 0
                
                if deviation > 0.25:
                    # Need to replan!
                    if verbose:
                        print(f"    Deviation {deviation:.1%} exceeds threshold (25%)")
                    
                    # Check if we can still replan
                    if replan_count < max_replans:
                        replan_count += 1
                        need_replan = True
                        if verbose:
                            print(f"  → Triggering replan #{replan_count}/{max_replans}")
                        break  # Exit task loop to replan
                    else:
                        # Hit replan limit!
                        if verbose:
                            print(f"    Replan limit reached ({replan_count}/{max_replans})")
                            print(f"  → Continuing with current plan (no more replans)")
                        # Don't break - continue executing remaining tasks
            
            # If we don't need to replan, we're done with the mission loop
            if not need_replan:
                break
        
        # ========================================================================
        # CRITICAL: Ensure return_to_base happens
        # ========================================================================
        if "return_to_base" not in completed_tasks:
            if verbose:
                print(f"\n{'='*80}")
                print(f" Executing final return to base")
                print(f"{'='*80}")
            
            energy_pct = self.simulator.get_energy_level_percentage()
            
            if energy_pct >= 20:  # Need at least 20% for safe return
                task_data = self.lookup["return_to_base"]
                result = self.simulator.simulate_task(
                    task_name="return_to_base",
                    duration=task_data["duration"],
                    modules_used=task_data["modules_used"],
                    distance=task_data.get("distance", 0),
                    depth_change=task_data.get("depth_change", 0)
                )
                
                if result["success"]:
                    completed_tasks.append("return_to_base")
                    # Don't add value - return_to_base has minimal value
                    if verbose:
                        print(f"\n✓ return_to_base")
                        print(f"  Actual: {result['actual_energy_wh']:.1f} Wh")
                        print(f"  Final energy: {result['remaining_percentage']:.1f}%")
                else:
                    if verbose:
                        print(f"\n WARNING: Could not complete return_to_base!")
                        print(f"   Reason: {result['error']}")
            else:
                if verbose:
                    print(f"\n WARNING: Insufficient energy ({energy_pct:.1f}%) for return_to_base!")
                    print(f"   ROV may not make it back safely!")
        
        # Print final summary
        if verbose:
            print(f"\n{'='*80}")
            print(f"MISSION SUMMARY")
            print(f"{'='*80}")
            print(f"Tasks completed: {len(completed_tasks)}")
            print(f"Task list: {completed_tasks}")
            print(f"Total value: {total_value:.1f}")
            print(f"Energy used: {self.simulator.initial_capacity - self.simulator.get_energy_level_wh():.1f} Wh")
            print(f"Remaining: {self.simulator.get_energy_level_percentage():.1f}%")
            print(f"Replans triggered: {replan_count}/{max_replans}")
            print(f"Total planning operations: {planning_iteration} (1 initial + {replan_count} replans)")
        
        return {
            "tasks": completed_tasks,
            "value": total_value,
            "energy_used": self.simulator.initial_capacity - self.simulator.get_energy_level_wh(),
            "replans": replan_count
        }


if __name__ == "__main__":
    executor = MissionExecutor()
    result = executor.run_mission(verbose=True, max_replans=6)
    print(f"\n{'='*80}")
    print(f"TEST RESULT:")
    print(f"  Tasks: {len(result['tasks'])}")
    print(f"  Value: {result['value']}")
    print(f"  Replans: {result['replans']}")
    print(f"{'='*80}")