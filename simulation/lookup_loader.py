"""
Lookup table loader
"""
import csv

def load_lookup_table(path):
    """
    Load task data from CSV file.
    
    CSV columns:
    - task_name: Name of the task
    - energy_drop: Predicted energy consumption (%)
    - duration: Task duration (minutes)
    - modules_used: Hardware modules needed (e.g., "camera+sonar")
    - depth_change: Depth change during task (meters)
    - distance: Horizontal distance traveled (meters)
    
    Returns:
        dict: {task_name: {energy_drop, duration, modules_used, depth_change, distance}}
    """
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        return {
            row["task_name"]: {
                "energy_drop": int(row["energy_drop"]),
                "duration": int(row["duration"]),
                "modules_used": row["modules_used"],
                "depth_change": int(row["depth_change"]),  
                "distance": int(row["distance"]),                     
            }
            for row in reader
        }


if __name__ == "__main__":
    # Test the loader
    table = load_lookup_table("data/lookup_table.csv")
    
    print("Lookup Table Loaded Successfully!")
    print(f"Tasks found: {len(table)}")
    print("\nSample task (inspect_pipeline):")
    print(table["inspect_pipeline"])
    
    # Verify all fields present
    sample_task = list(table.values())[0]
    expected_fields = ["energy_drop", "duration", "modules_used", "depth_change", "distance"]
    
    for field in expected_fields:
        if field in sample_task:
            print(f"  ✓ {field}: {sample_task[field]}")
        else:
            print(f"   {field}: MISSING!")