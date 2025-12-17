"""
Energy-aware decision tree - FINAL VERSION
emergency_surface excluded from normal planning
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

class TaskPriority(Enum):
    CRITICAL = 3
    HIGH = 2
    NORMAL = 1
    RETURN_HOME = 4
    LOW=0

@dataclass
class Task:
    name: str
    energy_cost: int
    duration: int
    modules_used: str
    priority: TaskPriority
    value: float
    repeatable: bool = True
    
    def __hash__(self):
        return hash(self.name)

class EnergyPlanner:
    
    def __init__(self, initial_energy: int, lookup_table: Dict[str, Dict],
                 safety_margin: float = 0.15, max_mission_duration: int = 60):
        self.initial_energy = initial_energy
        self.safety_margin = safety_margin
        self.safe_energy_threshold = initial_energy * safety_margin
        self.max_mission_duration = max_mission_duration
        self.tasks = self._load_tasks(lookup_table)
        
    def _load_tasks(self, lookup_table: Dict[str, Dict]) -> Dict[str, Task]:
        
        priority_map = {
            "inspect_pipeline": (TaskPriority.CRITICAL, 100.0, False),
            "collect_sample": (TaskPriority.HIGH, 80.0, False),
            "scan_with_sonar": (TaskPriority.HIGH, 80.0, False),
            "perform_survey": (TaskPriority.NORMAL, 60.0, False),
            "take_photo": (TaskPriority.NORMAL, 50.0, False),
            "measure_water_quality": (TaskPriority.NORMAL, 40.0, False),
            "navigate_to_waypoint": (TaskPriority.LOW, 10.0, False),
            "return_to_base": (TaskPriority.RETURN_HOME, 10.0, False),
            "idle": (TaskPriority.NORMAL, 0.0, True),
            "emergency_surface": (TaskPriority.CRITICAL, 100.0, False),
        }

        
        tasks = {}
        for task_name, data in lookup_table.items():
            if task_name == "emergency_surface":
                continue
            
            if task_name in priority_map:
                priority, value, repeatable = priority_map[task_name]
            else:
                priority, value, repeatable = TaskPriority.NORMAL, 10.0, True
            
            tasks[task_name] = Task(
                name=task_name,
                energy_cost=data["energy_drop"],
                duration=data["duration"],
                modules_used=data["modules_used"],
                priority=priority,
                value=value,
                repeatable=repeatable
            )
        
        return tasks
    
    def get_feasible_tasks(self, current_energy: int, completed_tasks: List[str],
                          elapsed_time: int) -> List[Task]:
        
        feasible = []
        
        for task in self.tasks.values():
            if task.name in completed_tasks and not task.repeatable:
                continue
            
            if task.energy_cost > (current_energy - self.safe_energy_threshold):
                continue
            
            if elapsed_time + task.duration > self.max_mission_duration:
                continue
            
            feasible.append(task)
        
        feasible.sort(key=lambda t: (t.priority.value, t.value), reverse=True)
        return feasible
    
    def select_next_task(self, current_energy: int, completed_tasks: List[str],
                        elapsed_time: int, strategy: str = "greedy_value") -> Optional[Task]:
        
        feasible = self.get_feasible_tasks(current_energy, completed_tasks, elapsed_time)
        
        if not feasible:
            return None
        
        if strategy == "greedy_value":
            return feasible[0]
        elif strategy == "greedy_efficiency":
            feasible.sort(key=lambda t: t.value / max(t.energy_cost, 1), reverse=True)
            return feasible[0]
        else:
            raise ValueError(f"Unknown strategy: {strategy}")
    
    def should_return_home(self, current_energy: int, elapsed_time: int,
                          feasible_tasks: List[Task] = None) -> bool:
        
        if "return_to_base" not in self.tasks:
            return False
        
        return_task = self.tasks["return_to_base"]
        energy_needed = return_task.energy_cost + self.safe_energy_threshold
        
        if current_energy <= energy_needed * 1.5:
            return True
        
        if current_energy < 30: #return_to base=12% + safety margin=15%, rounded up
            return True
        
        time_needed = return_task.duration
        time_remaining = self.max_mission_duration - elapsed_time
        if time_remaining <= time_needed * 1.5:
            return True
        
        return False
    
    def estimate_remaining_value(self, current_energy: int, completed_tasks: List[str],
                                elapsed_time: int) -> float:
        
        feasible = self.get_feasible_tasks(current_energy, completed_tasks, elapsed_time)
        feasible.sort(key=lambda t: t.value / max(t.energy_cost, 1), reverse=True)
        
        remaining_value = 0
        energy_left = current_energy - self.safe_energy_threshold
        time_left = self.max_mission_duration - elapsed_time
        
        for task in feasible:
            if task.energy_cost <= energy_left and task.duration <= time_left:
                remaining_value += task.value
                energy_left -= task.energy_cost
                time_left -= task.duration
        
        return remaining_value
    
    def get_return_home_task(self) -> Optional[Task]:
        return self.tasks.get("return_to_base")