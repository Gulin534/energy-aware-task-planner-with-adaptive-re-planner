"""
Realistic BlueROV2 simulator with physics-based energy consumption.

Models:
- Thruster power consumption based on speed/depth
- Sensor power draw
- Environmental effects (currents, depth)
- Battery discharge characteristics
"""

import math
import random
from typing import Dict, Tuple, Optional
from dataclasses import dataclass

@dataclass
class ROVState:
    """Current state of the ROV"""
    position: Tuple[float, float, float]  # (x, y, depth)
    velocity: Tuple[float, float, float]
    battery_voltage: float  # Volts
    battery_current: float  # Amps
    battery_capacity_remaining: float  # Wh
    depth: float  # meters
    heading: float  # degrees
    active_modules: list
    time_elapsed: float  # seconds

class BlueROV2Simulator:
    """
    Physics-based simulator for BlueROV2 energy consumption.
    
    Based on actual BlueROV2 specifications:
    - Battery: 14.8V, 18Ah LiPo (266 Wh nominal)
    - Thrusters: 8x T200, ~10W idle, ~200W max each
    - Sensors: Various power draws
    """
    
    def __init__(self, 
                 battery_capacity_wh: float = 266.0,
                 initial_voltage: float = 16.8,  # Fully charged 4S LiPo
                 depth: float = 0.0,
                 current_speed: Tuple[float, float, float] = (0, 0, 0),
                 uncertainty_level: float = 0.15):  # NEW PARAMETER!
        
        self.battery_capacity_wh = battery_capacity_wh
        self.initial_capacity = battery_capacity_wh
        self.uncertainty_level = uncertainty_level  # Store uncertainty level
        
        self.state = ROVState(
            position=(0.0, 0.0, depth),
            velocity=(0, 0, 0),
            battery_voltage=initial_voltage,
            battery_current=0.0,
            battery_capacity_remaining=battery_capacity_wh,
            depth=depth,
            heading=0.0,
            active_modules=[],
            time_elapsed=0.0
        )
        
        # Environmental conditions
        self.water_current = current_speed  # m/s
        self.water_temperature = 15.0  # Celsius (affects battery)
        
        # Power consumption profiles (Watts)
        self.module_power = {
            "idle": 15.0,  # Electronics + minimal thrusters
            "thrusters_low": 50.0,
            "thrusters_medium": 150.0,
            "thrusters_high": 400.0,
            "camera": 5.0,
            "lights": 25.0,
            "sonar": 15.0,
            "manipulator": 30.0,
            "sensors": 8.0,
            "navigation": 10.0,
        }
    
    def get_energy_level_percentage(self) -> float:
        """Get remaining energy as percentage"""
        return (self.state.battery_capacity_remaining / self.initial_capacity) * 100
    
    def get_energy_level_wh(self) -> float:
        """Get remaining energy in Wh"""
        return self.state.battery_capacity_remaining
    
    def _calculate_thruster_power(self, distance: float, duration: float, depth_change: float) -> float:
        """
        Calculate thruster power based on movement requirements.
        
        Power increases with:
        - Speed (distance/time)
        - Depth changes (fighting buoyancy)
        - Water currents
        """
        
        # Calculate required speed
        horizontal_speed = distance / max(duration, 1)  # m/s
        vertical_speed = abs(depth_change) / max(duration, 1)  # m/s
        
        # Base thruster power for horizontal movement
        # Power scales roughly with velocity^2 (drag)
        current_resistance = math.sqrt(sum(c**2 for c in self.water_current))
        effective_speed = horizontal_speed + current_resistance
        horizontal_power = 20 + (effective_speed ** 2) * 15  # Watts
        
        # Additional power for depth changes
        # Fighting buoyancy + water resistance
        vertical_power = abs(vertical_speed) * 80  # Watts per m/s
        
        # Depth pressure effect (thrusters less efficient at depth)
        depth_factor = 1 + (self.state.depth / 100) * 0.1  # 10% per 100m
        
        total_power = (horizontal_power + vertical_power) * depth_factor
        
        return max(total_power, self.module_power["thrusters_low"])
    
    def _calculate_module_power(self, modules_used: str) -> float:
        """Calculate total power for active modules"""
        
        if modules_used == "none":
            return self.module_power["idle"]
        
        total_power = self.module_power["idle"]  # Base load
        
        # Parse module string (e.g., "camera+sonar+lights")
        modules = modules_used.lower().split('+')
        
        for module in modules:
            module = module.strip()
            if module in self.module_power:
                total_power += self.module_power[module]
            elif module == "thrusters":
                # Use medium thruster power as default
                total_power += self.module_power["thrusters_medium"]
        
        return total_power
    
    def _update_battery_voltage(self):
        """
        Update battery voltage based on remaining capacity.
        LiPo voltage curves from ~16.8V (full) to ~14.0V (empty)
        """
        
        capacity_fraction = self.state.battery_capacity_remaining / self.initial_capacity
        
        # Typical LiPo 4S discharge curve
        if capacity_fraction > 0.9:
            voltage = 16.8
        elif capacity_fraction > 0.5:
            voltage = 16.8 - (0.9 - capacity_fraction) * 2.5
        elif capacity_fraction > 0.2:
            voltage = 15.8 - (0.5 - capacity_fraction) * 3.0
        else:
            voltage = 14.8 - (0.2 - capacity_fraction) * 4.0
        
        # Temperature effects
        temp_factor = 1 - (20 - self.water_temperature) * 0.01
        voltage *= temp_factor
        
        self.state.battery_voltage = max(voltage, 12.0)  # Cutoff voltage
    
    def simulate_task(self, 
                     task_name: str,
                     duration: float,  # minutes
                     modules_used: str,
                     distance: float = 0,  # meters
                     depth_change: float = 0) -> Dict:
        """
        Simulate a task and return actual energy consumption.
        
        Returns:
            dict with actual_energy_wh, actual_duration, voltage, current, etc.
        """
        
        duration_seconds = duration * 60
        
        # Calculate power consumption
        thruster_power = self._calculate_thruster_power(distance, duration_seconds, depth_change)
        module_power = self._calculate_module_power(modules_used)
        total_power = thruster_power + module_power
        
        # Add random variation based on uncertainty level
        min_var = 1.0 - self.uncertainty_level
        max_var = 1.0 + self.uncertainty_level
        variation = random.uniform(min_var, max_var)
        total_power *= variation
        
        # Calculate energy consumption (Power * Time)
        energy_consumed_wh = (total_power * duration_seconds) / 3600  # Convert to Wh
        
        # Update state
        self.state.battery_capacity_remaining -= energy_consumed_wh
        self.state.time_elapsed += duration_seconds
        self.state.depth += depth_change
        
        # Update voltage
        self._update_battery_voltage()
        
        # Calculate current draw
        self.state.battery_current = total_power / self.state.battery_voltage
        
        # Check for critical battery
        if self.state.battery_capacity_remaining < 0:
            self.state.battery_capacity_remaining = 0
            return {
                "success": False,
                "error": "Battery depleted",
                "actual_energy_wh": energy_consumed_wh,
                "actual_duration": duration
            }
        
        return {
            "success": True,
            "actual_energy_wh": energy_consumed_wh,
            "actual_duration": duration,
            "voltage": self.state.battery_voltage,
            "current": self.state.battery_current,
            "power": total_power,
            "remaining_capacity_wh": self.state.battery_capacity_remaining,
            "remaining_percentage": self.get_energy_level_percentage(),
            "variation_factor": variation
        }
    
    def get_telemetry(self) -> Dict:
        """Get current ROV telemetry data (mimics real MAVLink data)"""
        return {
            "battery_voltage": self.state.battery_voltage,
            "battery_current": self.state.battery_current,
            "battery_remaining": self.get_energy_level_percentage(),
            "depth": self.state.depth,
            "heading": self.state.heading,
            "position": self.state.position,
            "time_elapsed": self.state.time_elapsed,
            "active_modules": self.state.active_modules
        }
    
    def estimate_remaining_mission_time(self, average_power_w: float = 100) -> float:
        """
        Estimate how much mission time is left (minutes).
        Based on current battery state and expected power consumption.
        """
        
        if average_power_w <= 0:
            return 0
        
        remaining_wh = self.state.battery_capacity_remaining
        remaining_hours = remaining_wh / average_power_w
        
        return remaining_hours * 60  # Convert to minutes


class EnergyPredictor:
    """
    Predict energy consumption for tasks based on historical data.
    Can learn from actual measurements to improve predictions.
    """
    
    def __init__(self):
        self.historical_data = {}  # task_name -> list of actual consumptions
        self.prediction_error = {}  # task_name -> mean absolute error
    
    def record_actual_consumption(self, task_name: str, predicted: float, actual: float):
        """Record actual vs predicted for learning"""
        
        if task_name not in self.historical_data:
            self.historical_data[task_name] = []
        
        self.historical_data[task_name].append({
            "predicted": predicted,
            "actual": actual,
            "error": abs(actual - predicted) / predicted if predicted > 0 else 0
        })
        
        # Update prediction error estimate
        errors = [d["error"] for d in self.historical_data[task_name]]
        self.prediction_error[task_name] = sum(errors) / len(errors)
    
    def get_prediction_with_uncertainty(self, task_name: str, base_prediction: float) -> Tuple[float, float]:
        """
        Get predicted energy with uncertainty bounds.
        
        Returns:
            (mean_prediction, std_deviation)
        """
        
        if task_name not in self.prediction_error:
            # No historical data, use conservative estimate
            return (base_prediction * 1.15, base_prediction * 0.2)
        
        error = self.prediction_error[task_name]
        adjusted_prediction = base_prediction * (1 + error)
        uncertainty = base_prediction * error
        
        return (adjusted_prediction, uncertainty)