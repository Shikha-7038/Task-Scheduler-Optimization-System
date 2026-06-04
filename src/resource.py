"""
Resource class representing workers/machines with skills and availability
"""

from dataclasses import dataclass
from typing import Set, List


@dataclass
class Resource:
    """
    Represents a resource that can execute tasks
    
    Attributes:
        resource_id: Unique identifier (e.g., "R1", "R2")
        name: Human-readable resource name
        skills: Set of skills this resource possesses
        shift_start: Hour when shift starts (0-23)
        shift_end: Hour when shift ends (0-23)
        max_hours_per_day: Maximum working hours per day
    """
    
    resource_id: str
    name: str
    skills: Set[str]
    shift_start: int
    shift_end: int
    max_hours_per_day: int
    
    def __post_init__(self):
        """Validate resource data"""
        if not 0 <= self.shift_start <= 23:
            raise ValueError(f"Resource {self.resource_id}: Invalid shift_start")
        if not 0 <= self.shift_end <= 23:
            raise ValueError(f"Resource {self.resource_id}: Invalid shift_end")
        if self.shift_start >= self.shift_end:
            raise ValueError(f"Resource {self.resource_id}: shift_start must be before shift_end")
        if self.max_hours_per_day <= 0:
            raise ValueError(f"Resource {self.resource_id}: max_hours_per_day must be positive")
    
    def can_do_task(self, skill_required: str) -> bool:
        """Check if resource has required skill"""
        return skill_required in self.skills
    
    def get_available_hours_per_day(self) -> int:
        """Calculate total available hours per day"""
        return self.shift_end - self.shift_start
    
    def __repr__(self):
        return f"Resource({self.resource_id}: {self.name}, skills={self.skills}, shift={self.shift_start}-{self.shift_end})"