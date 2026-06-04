"""
Task class representing a schedulable unit of work
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Task:
    """
    Represents a task to be scheduled
    
    Attributes:
        task_id: Unique identifier (e.g., "T1", "T2")
        name: Human-readable task name
        duration: Execution time in hours
        deadline: Time by which task must complete (hours from start)
        priority: Higher number = more important (1-10)
        profit: Value/score earned if completed (optional)
        skill_required: Skill needed to execute this task
        dependencies: List of task_ids that must complete before this task
    """
    
    task_id: str
    name: str
    duration: int
    deadline: int
    priority: int
    profit: int
    skill_required: str
    dependencies: List[str] = None
    
    def __post_init__(self):
        """Validate task data after initialization"""
        if self.duration <= 0:
            raise ValueError(f"Task {self.task_id}: Duration must be positive")
        if self.deadline <= 0:
            raise ValueError(f"Task {self.task_id}: Deadline must be positive")
        if not 1 <= self.priority <= 10:
            raise ValueError(f"Task {self.task_id}: Priority must be between 1-10")
        if self.profit < 0:
            raise ValueError(f"Task {self.task_id}: Profit cannot be negative")
        if self.dependencies is None:
            self.dependencies = []
    
    def __lt__(self, other):
        """
        Less-than comparison for priority queue
        Higher priority tasks come first
        """
        return self.priority > other.priority
    
    def __repr__(self):
        return f"Task({self.task_id}: {self.name}, dur={self.duration}, ddl={self.deadline}, prio={self.priority})"