"""
Utility functions for file I/O, data parsing, and helpers
"""

import csv
from typing import List, Dict, Tuple
from src.task import Task
from src.resource import Resource


def read_tasks_from_csv(filepath: str) -> List[Task]:
    """
    Read tasks from CSV file
    
    Expected CSV columns:
    task_id,name,duration,deadline,priority,profit,skill_required,dependencies
    
    Example:
    T1,Design Database,4,24,5,100,backend,
    T2,Implement API,6,32,8,200,backend,T1
    """
    tasks = []
    
    try:
        with open(filepath, 'r') as file:
            reader = csv.DictReader(file)
            
            for row in reader:
                # Parse dependencies (semicolon or pipe separated)
                deps_str = row.get('dependencies', '').strip()
                dependencies = []
                if deps_str:
                    # Handle both ; and | separators
                    deps_str = deps_str.replace('|', ';')
                    dependencies = [d.strip() for d in deps_str.split(';') if d.strip()]
                
                task = Task(
                    task_id=row['task_id'].strip(),
                    name=row['name'].strip(),
                    duration=int(row['duration']),
                    deadline=int(row['deadline']),
                    priority=int(row['priority']),
                    profit=int(row['profit']),
                    skill_required=row['skill_required'].strip(),
                    dependencies=dependencies
                )
                tasks.append(task)
    
    except FileNotFoundError:
        print(f"Error: File {filepath} not found")
        raise
    except KeyError as e:
        print(f"Error: Missing column in CSV - {e}")
        raise
    
    return tasks


def read_resources_from_csv(filepath: str) -> List[Resource]:
    """
    Read resources from CSV file
    
    Expected CSV columns:
    resource_id,name,skills,shift_start,shift_end,max_hours_per_day
    
    Example:
    R1,Alice,backend|database,9,17,8
    R2,Bob,frontend|ui,10,18,8
    """
    resources = []
    
    try:
        with open(filepath, 'r') as file:
            reader = csv.DictReader(file)
            
            for row in reader:
                # Parse skills (pipe or semicolon separated)
                skills_str = row['skills'].strip()
                skills = set()
                if skills_str:
                    skills_str = skills_str.replace('|', ';')
                    skills = set(s.strip() for s in skills_str.split(';') if s.strip())
                
                resource = Resource(
                    resource_id=row['resource_id'].strip(),
                    name=row['name'].strip(),
                    skills=skills,
                    shift_start=int(row['shift_start']),
                    shift_end=int(row['shift_end']),
                    max_hours_per_day=int(row['max_hours_per_day'])
                )
                resources.append(resource)
    
    except FileNotFoundError:
        print(f"Error: File {filepath} not found")
        raise
    
    return resources


def write_schedule_to_csv(schedule: List[Dict], filepath: str):
    """Write optimized schedule to CSV file"""
    if not schedule:
        print("Warning: No schedule to write")
        return
    
    # Define the exact fields we want in the CSV
    fieldnames = ['task_id', 'task_name', 'resource_id', 'resource_name', 
                  'start_time', 'end_time', 'duration', 'deadline', 
                  'completed_on_time', 'profit_earned']
    
    with open(filepath, 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        
        # Only include the fields we want, ignore extra fields like 'priority'
        for row in schedule:
            filtered_row = {}
            for field in fieldnames:
                filtered_row[field] = row.get(field, '')
            writer.writerow(filtered_row)


def write_missed_tasks_to_csv(missed_tasks: List[Dict], filepath: str):
    """Write missed tasks to CSV file"""
    with open(filepath, 'w', newline='') as file:
        fieldnames = ['task_id', 'task_name', 'deadline', 'priority', 'profit_lost', 'reason']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        
        for row in missed_tasks:
            filtered_row = {}
            for field in fieldnames:
                filtered_row[field] = row.get(field, '')
            writer.writerow(filtered_row)


def print_timeline(schedule: List[Dict], horizon: int = 48):
    """
    Print a simple ASCII timeline of the schedule
    
    Args:
        schedule: List of scheduled tasks with start/end times
        horizon: Total time horizon to display (hours)
    """
    if not schedule:
        print("No tasks scheduled")
        return
    
    print("\n" + "=" * 80)
    print("EXECUTION TIMELINE")
    print("=" * 80)
    
    # Group by resource
    resources = {}
    for task in schedule:
        rid = task['resource_id']
        if rid not in resources:
            resources[rid] = []
        resources[rid].append(task)
    
    # Print timeline for each resource
    for resource_id, tasks in resources.items():
        print(f"\nResource: {resource_id} ({tasks[0]['resource_name']})")
        print("-" * 70)
        
        # Create timeline string (each hour = 2 characters)
        timeline = [' '] * (horizon * 2)
        
        for task in tasks:
            start = task['start_time']
            end = task['end_time']
            for t in range(start, min(end, horizon)):
                timeline[t * 2] = '█'
                timeline[t * 2 + 1] = '█'
            # Label the task
            if start < horizon:
                label_pos = start * 2
                if label_pos + len(task['task_id']) < len(timeline):
                    for i, ch in enumerate(task['task_id']):
                        if label_pos + i < len(timeline):
                            timeline[label_pos + i] = ch
        
        # Print timeline
        print("Time: ", end="")
        for h in range(0, horizon, 4):
            print(f"{h:>4}", end="")
        print()
        
        print("      ", end="")
        for h in range(0, horizon, 4):
            print("----", end="")
        print()
        
        print("      ", end="")
        timeline_str = ''.join(timeline[:horizon * 2])
        print(timeline_str)
    
    print("\n" + "=" * 80)


def validate_dependencies(tasks: List[Task]) -> Tuple[bool, List[str]]:
    """
    Validate that all dependencies exist and no circular dependencies
    
    Returns:
        (is_valid, error_messages)
    """
    errors = []
    task_ids = {t.task_id for t in tasks}
    
    # Check all dependencies exist
    for task in tasks:
        for dep in task.dependencies:
            if dep not in task_ids:
                errors.append(f"Task {task.task_id} depends on {dep} which doesn't exist")
    
    # Check for circular dependencies using DFS
    visited = set()
    recursion_stack = set()
    
    def has_cycle(task_id: str, task_map: Dict) -> bool:
        visited.add(task_id)
        recursion_stack.add(task_id)
        
        for dep in task_map[task_id].dependencies:
            if dep not in visited:
                if has_cycle(dep, task_map):
                    return True
            elif dep in recursion_stack:
                errors.append(f"Circular dependency detected involving {task_id} and {dep}")
                return True
        
        recursion_stack.remove(task_id)
        return False
    
    task_map = {t.task_id: t for t in tasks}
    for task in tasks:
        if task.task_id not in visited:
            has_cycle(task.task_id, task_map)
    
    return len(errors) == 0, errors