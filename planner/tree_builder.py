"""
Improved tree builder with multiple search strategies.
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from queue import PriorityQueue
import copy

@dataclass
class MissionPlan:
    """Represents a complete or partial mission plan"""
    path: List[Tuple[str, int]]
    cumulative_energy: int
    remaining_energy: int
    cumulative_value: float
    cumulative_time: int
    completed: bool = False
    note: str = ""
    
    def __lt__(self, other):
        return self.cumulative_value > other.cumulative_value


class ImprovedTreeBuilder:
    
    def __init__(self, planner):
        self.planner = planner
        self.stats = {
            "nodes_explored": 0,
            "nodes_pruned": 0,
            "max_depth_reached": 0
        }
    
    def build_full_tree(self, initial_energy: int, max_depth: int = 6,
                       min_value_threshold: float = 0.0) -> List[MissionPlan]:
        
        self.stats = {"nodes_explored": 0, "nodes_pruned": 0, "max_depth_reached": 0}
        
        return self._build_recursive(
            energy=initial_energy,
            path=[],
            cumulative_energy=0,
            cumulative_value=0.0,
            cumulative_time=0,
            depth=0,
            max_depth=max_depth,
            min_value_threshold=min_value_threshold
        )
    
    def _build_recursive(self, energy: int, path: List[Tuple[str, int]],
                        cumulative_energy: int, cumulative_value: float,
                        cumulative_time: int, depth: int, max_depth: int,
                        min_value_threshold: float) -> List[MissionPlan]:
        
        self.stats["nodes_explored"] += 1
        self.stats["max_depth_reached"] = max(self.stats["max_depth_reached"], depth)
        
        if depth >= max_depth or energy <= self.planner.safe_energy_threshold:
            return [MissionPlan(
                path=path,
                cumulative_energy=cumulative_energy,
                remaining_energy=energy,
                cumulative_value=cumulative_value,
                cumulative_time=cumulative_time,
                completed=True,
                note="Max depth or low energy"
            )]
        
        completed_tasks = [t[0] for t in path]
        feasible_tasks = self.planner.get_feasible_tasks(energy, completed_tasks, cumulative_time)
        
        if not feasible_tasks:
            return [MissionPlan(
                path=path,
                cumulative_energy=cumulative_energy,
                remaining_energy=energy,
                cumulative_value=cumulative_value,
                cumulative_time=cumulative_time,
                completed=True,
                note="No feasible tasks"
            )]
        
        # ONLY return home if CRITICAL energy or almost out of time
        time_left = self.planner.max_mission_duration - cumulative_time
        if energy < 35 or time_left < 17:
            return_task = self.planner.tasks["return_to_base"]
            return [MissionPlan(
                path=path + [(return_task.name, return_task.energy_cost)],
                cumulative_energy=cumulative_energy + return_task.energy_cost,
                remaining_energy=energy - return_task.energy_cost,
                cumulative_value=cumulative_value + return_task.value,
                cumulative_time=cumulative_time + return_task.duration,
                completed=True,
                note="Returned to base"
            )]
        
        all_branches = []
        
        for task in feasible_tasks:
            if task.name == "return_to_base":
                continue
            
            new_energy = energy - task.energy_cost
            new_value = cumulative_value + task.value
            
            if new_value < min_value_threshold:
                self.stats["nodes_pruned"] += 1
                continue
            
            new_path = path + [(task.name, task.energy_cost)]
            new_cumulative = cumulative_energy + task.energy_cost
            new_time = cumulative_time + task.duration
            
            sub_branches = self._build_recursive(
                energy=new_energy,
                path=new_path,
                cumulative_energy=new_cumulative,
                cumulative_value=new_value,
                cumulative_time=new_time,
                depth=depth + 1,
                max_depth=max_depth,
                min_value_threshold=min_value_threshold
            )
            
            all_branches.extend(sub_branches)
        
        if not all_branches:
            return [MissionPlan(
                path=path,
                cumulative_energy=cumulative_energy,
                remaining_energy=energy,
                cumulative_value=cumulative_value,
                cumulative_time=cumulative_time,
                completed=False,
                note="No branches extended"
            )]
        
        return all_branches
    
    def beam_search(self, initial_energy: int, beam_width: int = 5,
                   max_depth: int = 10) -> List[MissionPlan]:
        
        self.stats = {"nodes_explored": 0, "nodes_pruned": 0, "max_depth_reached": 0}
        
        current_beam = [MissionPlan(
            path=[],
            cumulative_energy=0,
            remaining_energy=initial_energy,
            cumulative_value=0.0,
            cumulative_time=0
        )]
        
        completed_plans = []
        
        for depth in range(max_depth):
            self.stats["max_depth_reached"] = depth
            next_beam = []
            
            for plan in current_beam:
                self.stats["nodes_explored"] += 1
                
                if plan.completed:
                    completed_plans.append(plan)
                    continue
                
                completed_tasks = [t[0] for t in plan.path]
                feasible_tasks = self.planner.get_feasible_tasks(
                    plan.remaining_energy, 
                    completed_tasks, 
                    plan.cumulative_time
                )
                
                if not feasible_tasks:
                    plan.completed = True
                    plan.note = "No feasible tasks"
                    completed_plans.append(plan)
                    continue
                
                # ONLY return home if CRITICAL energy or almost out of time
                time_left = self.planner.max_mission_duration - plan.cumulative_time
                if plan.remaining_energy < 35 or time_left < 17:
                    return_task = self.planner.tasks["return_to_base"]
                    final_plan = MissionPlan(
                        path=plan.path + [(return_task.name, return_task.energy_cost)],
                        cumulative_energy=plan.cumulative_energy + return_task.energy_cost,
                        remaining_energy=plan.remaining_energy - return_task.energy_cost,
                        cumulative_value=plan.cumulative_value + return_task.value,
                        cumulative_time=plan.cumulative_time + return_task.duration,
                        completed=True,
                        note="Returned to base"
                    )
                    completed_plans.append(final_plan)
                    continue
                
                for task in feasible_tasks:
                    if task.name == "return_to_base":
                        continue
                    
                    new_plan = MissionPlan(
                        path=plan.path + [(task.name, task.energy_cost)],
                        cumulative_energy=plan.cumulative_energy + task.energy_cost,
                        remaining_energy=plan.remaining_energy - task.energy_cost,
                        cumulative_value=plan.cumulative_value + task.value,
                        cumulative_time=plan.cumulative_time + task.duration
                    )
                    next_beam.append(new_plan)
            
            next_beam.sort(key=lambda p: p.cumulative_value, reverse=True)
            pruned = len(next_beam) - beam_width
            if pruned > 0:
                self.stats["nodes_pruned"] += pruned
            
            current_beam = next_beam[:beam_width]
            
            if not current_beam:
                break
        
        completed_plans.extend(current_beam)
        
        return completed_plans
    
    def find_optimal_plan(self, initial_energy: int, max_depth: int = 10) -> MissionPlan:
        
        plans = self.beam_search(initial_energy, beam_width=1, max_depth=max_depth)
        
        if not plans:
            return MissionPlan(
                path=[],
                cumulative_energy=0,
                remaining_energy=initial_energy,
                cumulative_value=0.0,
                cumulative_time=0,
                note="No valid plan found"
            )
        
        return max(plans, key=lambda p: p.cumulative_value)


def build_full_tree(energy: int, lookup: Dict, path: Optional[List] = None,
                   cumulative: int = 0, depth: int = 0, max_depth: int = 6) -> List[Dict]:
    
    from planner.decision_tree import EnergyPlanner
    
    planner = EnergyPlanner(energy, lookup)
    builder = ImprovedTreeBuilder(planner)
    plans = builder.build_full_tree(energy, max_depth=max_depth)
    
    return [
        {
            "path": plan.path,
            "cumulative_energy": plan.cumulative_energy,
            "remaining_energy": plan.remaining_energy,
            "note": plan.note
        }
        for plan in plans
    ]