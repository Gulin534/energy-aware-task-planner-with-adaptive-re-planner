"""
HOLOOCEAN VALIDATION - FINAL VERSION
"""

import holoocean
import numpy as np
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from simulation.mission_executor import MissionExecutor

class HoloOceanSimulator:
    
    def __init__(self, battery_capacity_wh=266.0, initial_voltage=16.8, 
                 depth=0.0, current_speed=(0, 0, 0), uncertainty_level=0.15):
        
        self.battery_capacity_wh = battery_capacity_wh
        self.initial_capacity = battery_capacity_wh
        self.current_energy_wh = battery_capacity_wh
        
        print("Starting HoloOcean...")
        self.env = holoocean.make(scenario_name="Dam-Hovering", show_viewport=True, ticks_per_sec=30)
        self.state = self.env.reset()
        print("Ready!")
        
        self.TICKS_PER_MINUTE = 30
        self.voltage = 16.8
        
    def get_energy_level_percentage(self) -> float:
        return (self.current_energy_wh / self.initial_capacity) * 100
    
    def get_energy_level_wh(self) -> float:
        return self.current_energy_wh
    
    def _execute_task_in_holoocean(self, task_name, duration_min):
        """Execute with realistic movements and calibrated energy"""
        duration_ticks = duration_min * self.TICKS_PER_MINUTE
        initial_energy = self.current_energy_wh
        
        print(f"    Executing: {task_name} ({duration_min} min)")
        
        # Calibrated energy rates
        energy_rates = {
            "inspect_pipeline": 18 / 30,
            "collect_sample": 15 / 20,
            "scan_with_sonar": 8 / 10,
            "take_photo": 6 / 5,
            "measure_water_quality": 7 / 8,
            "navigate_to_waypoint": 10 / 12,
            "perform_survey": 20 / 25,
            "return_to_base": 12 / 15,
            "emergency_surface": 8 / 5,
            "idle": 3 / 10
        }
        
        energy_rate_pct = energy_rates.get(task_name, 0.5)
        energy_wh_per_min = (energy_rate_pct / 100) * self.initial_capacity
        variation = random.uniform(0.70, 1.30)
        
        # Execute with realistic movements
        if task_name == "inspect_pipeline":
            # CHANGED: Simple forward movement on x-axis
            for tick in range(duration_ticks):
                command = [15, 0, -1, 0]  # X-axis forward
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
                
        elif task_name == "scan_with_sonar":
            for tick in range(duration_ticks):
                command = [0, 0, 0, 5]  # Rotate only
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
                
        elif task_name == "collect_sample":
            quarter = duration_ticks // 4
            for tick in range(duration_ticks):
                if tick < quarter:
                    command = [0, 5, -3, 0]  # Approach
                elif tick < 3 * quarter:
                    command = [0, 0, 0, 0]  # Hold
                else:
                    command = [0, -5, 3, 0]  # Return
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
                
        elif task_name == "return_to_base":
            # Simple upward movement on z-axis
            for tick in range(duration_ticks):
                command = [0, 0, 12, 0]  # Z-axis up (positive = ascend)
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
                
        elif task_name == "navigate_to_waypoint":
            for tick in range(duration_ticks):
                command = [-10, 0, 5, 0]  # Steady forward
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
                
        elif task_name == "perform_survey":
            quarter = duration_ticks // 4
            for tick in range(duration_ticks):
                if tick < quarter:
                    command = [10, 0, 0, 0]  # Forward
                elif tick < 2 * quarter:
                    command = [0, 5, 0, 0]  # Right
                elif tick < 3 * quarter:
                    command = [-10, 0, 0, 0]  # Backward
                else:
                    command = [0, -5, 0, 0]  # Left
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
                
        elif task_name == "take_photo":
            for tick in range(duration_ticks):
                if tick % 60 < 30:
                    command = [0, 0, 3, 0]
                else:
                    command = [0, 0, -3, 0]
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
                
        elif task_name == "measure_water_quality":
            third = duration_ticks // 3
            for tick in range(duration_ticks):
                if tick < third:
                    command = [0, 0, -6, 0]
                elif tick < 2 * third:
                    command = [0, 0, -3, 0]
                else:
                    command = [0, 0, 6, 0]
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
                
        else:
            for tick in range(duration_ticks):
                command = [0, 0, 0, 0]
                self.state = self.env.step(command)
                energy_this_tick = (energy_wh_per_min / self.TICKS_PER_MINUTE) * variation
                self.current_energy_wh -= energy_this_tick
        
        return initial_energy - self.current_energy_wh
    
    def simulate_task(self, task_name, duration, modules_used, distance=0, depth_change=0):
        
        actual_energy_wh = self._execute_task_in_holoocean(task_name, duration)
        
        capacity_fraction = self.current_energy_wh / self.initial_capacity
        if capacity_fraction > 0.9:
            self.voltage = 16.8
        elif capacity_fraction > 0.5:
            self.voltage = 16.8 - (0.9 - capacity_fraction) * 2.5
        else:
            self.voltage = 15.8 - (0.5 - capacity_fraction) * 3.0
        
        if self.current_energy_wh < 0:
            self.current_energy_wh = 0
            return {"success": False, "error": "Battery depleted"}
        
        return {
            "success": True,
            "actual_energy_wh": actual_energy_wh,
            "actual_duration": duration,
            "voltage": self.voltage,
            "remaining_capacity_wh": self.current_energy_wh,
            "remaining_percentage": self.get_energy_level_percentage(),
            "variation_factor": 1.0
        }
    
    def __del__(self):
        if hasattr(self, 'env'):
            del self.env

if __name__ == "__main__":
    print("\n" + "="*80)
    print("HOLOOCEAN VALIDATION")
    print("="*80)
    
    input("\nPress ENTER...")
    
    try:
        sim = HoloOceanSimulator(battery_capacity_wh=266.0)
        executor = MissionExecutor()
        executor.simulator = sim
        
        result = executor.run_mission(verbose=True, max_replans=8)
        
        energy_pct = result['energy_used']/266*100
        
        print("\n" + "="*80)
        print(f"Tasks: {len(result['tasks'])}")
        print(f"Energy: {energy_pct:.1f}%")
        print(f"Replans: {result['replans']}")
        print(f"Value: {result['value']}")
        print("="*80)
        
        with open("results/holoocean_validation_final.txt", 'w') as f:
            f.write(f"Tasks: {len(result['tasks'])}\n")
            f.write(f"Energy used: {energy_pct:.1f}%\n")
            f.write(f"Replans: {result['replans']}\n")
            f.write(f"Value: {result['value']}\n\n")
            f.write("Tasks:\n")
            for i, t in enumerate(result['tasks'], 1):
                f.write(f"{i}. {t}\n")
        
        print("\nSaved: results/holoocean_validation_final.txt")
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()