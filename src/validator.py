"""
Input validation and feasibility checking module
Ensures tasks and resources meet scheduling requirements
"""

from typing import List, Tuple, Dict, Set
from collections import defaultdict, deque

from src.task import Task
from src.resource import Resource


class TaskValidator:
    """
    Validates all inputs before scheduling
    
    Checks:
    - Task attribute validity (duration, deadline, priority ranges)
    - Resource attribute validity (shift hours, max hours)
    - Skill availability for all tasks
    - Dependency existence and no cycles
    - Feasibility of deadlines given workload
    - Resource capacity vs total workload
    """
    
    def __init__(self, tasks: List[Task], resources: List[Resource]):
        """
        Initialize validator with tasks and resources
        
        Args:
            tasks: List of Task objects to validate
            resources: List of Resource objects to validate
        """
        self.tasks = tasks
        self.resources = resources
        self.errors: List[str] = []
        self.warnings: List[str] = []
        
        # Build lookup maps
        self.task_map = {t.task_id: t for t in tasks}
        self.resource_map = {r.resource_id: r for r in resources}
    
    def validate_all(self) -> Tuple[bool, List[str], List[str]]:
        """
        Run all validation checks
        
        Returns:
            Tuple of (is_valid, errors_list, warnings_list)
        """
        self.errors = []
        self.warnings = []
        
        # Task-level validations
        self._validate_task_attributes()
        self._validate_resource_attributes()
        
        # Cross-validation
        self._validate_dependencies()
        self._validate_skill_availability()
        
        # Feasibility checks
        self._validate_deadline_feasibility()
        self._validate_capacity_feasibility()
        
        # Dependency cycle detection
        self._detect_circular_dependencies()
        
        is_valid = len(self.errors) == 0
        return is_valid, self.errors, self.warnings
    
    def _validate_task_attributes(self):
        """Validate individual task attributes"""
        for task in self.tasks:
            # Duration check
            if task.duration <= 0:
                self.errors.append(
                    f"Task {task.task_id}: Duration must be positive, got {task.duration}"
                )
            elif task.duration > 168:  # More than a week
                self.warnings.append(
                    f"Task {task.task_id}: Duration {task.duration}h exceeds typical weekly limit"
                )
            
            # Deadline check
            if task.deadline <= 0:
                self.errors.append(
                    f"Task {task.task_id}: Deadline must be positive, got {task.deadline}"
                )
            
            # Priority range check
            if not 1 <= task.priority <= 10:
                self.errors.append(
                    f"Task {task.task_id}: Priority must be 1-10, got {task.priority}"
                )
            
            # Profit check
            if task.profit < 0:
                self.errors.append(
                    f"Task {task.task_id}: Profit cannot be negative, got {task.profit}"
                )
            
            # Skill required check
            if not task.skill_required or task.skill_required.strip() == "":
                self.errors.append(
                    f"Task {task.task_id}: Skill required cannot be empty"
                )
            
            # Duration vs deadline sanity check
            if task.duration > task.deadline:
                self.warnings.append(
                    f"Task {task.task_id}: Duration ({task.duration}h) exceeds deadline ({task.deadline}h) - impossible to complete on time"
                )
    
    def _validate_resource_attributes(self):
        """Validate individual resource attributes"""
        for resource in self.resources:
            # Shift hours check
            if not 0 <= resource.shift_start <= 23:
                self.errors.append(
                    f"Resource {resource.resource_id}: shift_start must be 0-23, got {resource.shift_start}"
                )
            
            if not 0 <= resource.shift_end <= 24:
                self.errors.append(
                    f"Resource {resource.resource_id}: shift_end must be 0-24, got {resource.shift_end}"
                )
            
            if resource.shift_start >= resource.shift_end:
                self.errors.append(
                    f"Resource {resource.resource_id}: shift_start ({resource.shift_start}) must be before shift_end ({resource.shift_end})"
                )
            
            # Max hours check
            available_hours = resource.shift_end - resource.shift_start
            if resource.max_hours_per_day > available_hours:
                self.warnings.append(
                    f"Resource {resource.resource_id}: max_hours_per_day ({resource.max_hours_per_day}) "
                    f"exceeds shift length ({available_hours}h)"
                )
            
            if resource.max_hours_per_day <= 0:
                self.errors.append(
                    f"Resource {resource.resource_id}: max_hours_per_day must be positive"
                )
            
            # Skills check
            if not resource.skills:
                self.warnings.append(
                    f"Resource {resource.resource_id}: No skills defined - will be unusable"
                )
    
    def _validate_dependencies(self):
        """Validate that all dependencies reference existing tasks"""
        all_task_ids = set(self.task_map.keys())
        
        for task in self.tasks:
            for dep_id in task.dependencies:
                if dep_id not in all_task_ids:
                    self.errors.append(
                        f"Task {task.task_id}: Depends on '{dep_id}' which does not exist"
                    )
    
    def _validate_skill_availability(self):
        """
        Validate that each task's required skill exists in at least one resource
        """
        # Build set of all available skills across resources
        available_skills: Set[str] = set()
        for resource in self.resources:
            available_skills.update(resource.skills)
        
        # Check each task
        for task in self.tasks:
            if task.skill_required not in available_skills:
                self.errors.append(
                    f"Task {task.task_id}: Requires skill '{task.skill_required}' "
                    f"but no resource has this skill. Available skills: {available_skills}"
                )
    
    def _validate_deadline_feasibility(self):
        """
        Check if deadlines are feasible given total work before them
        This is a simplified check - assumes unlimited resources for estimation
        """
        # Sort tasks by deadline
        sorted_tasks = sorted(self.tasks, key=lambda t: t.deadline)
        
        cumulative_work = 0
        for task in sorted_tasks:
            cumulative_work += task.duration
            if cumulative_work > task.deadline:
                self.warnings.append(
                    f"Task {task.task_id}: Deadline {task.deadline}h may be infeasible - "
                    f"cumulative work before it is {cumulative_work}h (requires parallel execution)"
                )
    
    def _validate_capacity_feasibility(self):
        """
        Check if total workload exceeds available resource capacity
        """
        total_work = sum(t.duration for t in self.tasks)
        
        # Calculate maximum possible work (optimistic estimate)
        max_work = 0
        for resource in self.resources:
            # Assume 5-day work week for estimation
            daily_hours = resource.max_hours_per_day
            weekly_hours = daily_hours * 5
            max_work += weekly_hours
        
        # Check against total work
        if total_work > max_work:
            self.warnings.append(
                f"Total workload ({total_work}h) exceeds estimated weekly capacity ({max_work}h) - "
                f"may require overtime or extended timeline"
            )
    
    def _detect_circular_dependencies(self):
        """
        Detect cycles in task dependencies using DFS
        """
        if not self.tasks:
            return
        
        # Build adjacency list
        adj = defaultdict(list)
        for task in self.tasks:
            for dep in task.dependencies:
                adj[dep].append(task.task_id)
        
        # DFS cycle detection
        visited = set()
        recursion_stack = set()
        
        def has_cycle(node: str) -> bool:
            visited.add(node)
            recursion_stack.add(node)
            
            for neighbor in adj.get(node, []):
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in recursion_stack:
                    cycle_tasks = list(recursion_stack)
                    self.errors.append(
                        f"Circular dependency detected: {' → '.join(cycle_tasks)} → {neighbor}"
                    )
                    return True
            
            recursion_stack.remove(node)
            return False
        
        # Check each component
        for task in self.tasks:
            if task.task_id not in visited:
                has_cycle(task.task_id)
    
    def get_skill_gap_report(self) -> Dict:
        """
        Generate detailed report on skill availability vs requirements
        
        Returns:
            Dictionary with skill coverage analysis
        """
        # Available skills mapping
        skill_to_resources: Dict[str, List[str]] = {}
        for resource in self.resources:
            for skill in resource.skills:
                if skill not in skill_to_resources:
                    skill_to_resources[skill] = []
                skill_to_resources[skill].append(resource.resource_id)
        
        # Required skills
        required_skills: Dict[str, List[str]] = {}
        for task in self.tasks:
            skill = task.skill_required
            if skill not in required_skills:
                required_skills[skill] = []
            required_skills[skill].append(task.task_id)
        
        # Analyze gaps
        all_available = set(skill_to_resources.keys())
        all_required = set(required_skills.keys())
        
        missing_skills = all_required - all_available
        covered_skills = all_required & all_available
        
        # Find skills with insufficient resources
        insufficient_skills = []
        for skill in covered_skills:
            # Check if any resource has this skill (always true here)
            # Could add capacity checks
            pass
        
        return {
            'available_skills': list(all_available),
            'required_skills': list(all_required),
            'missing_skills': list(missing_skills),
            'covered_skills': list(covered_skills),
            'skill_to_resources': skill_to_resources,
            'skill_to_tasks': required_skills,
            'is_feasible': len(missing_skills) == 0,
            'skill_coverage_percentage': len(covered_skills) / len(all_required) * 100 if all_required else 100
        }
    
    def get_deadline_analysis(self) -> Dict:
        """
        Analyze deadline distribution and feasibility
        
        Returns:
            Dictionary with deadline statistics
        """
        if not self.tasks:
            return {}
        
        deadlines = [t.deadline for t in self.tasks]
        durations = [t.duration for t in self.tasks]
        
        # Find urgent tasks (deadline < minimum possible)
        min_possible = sum(sorted(durations)[:min(len(durations), 2)])  # Best case 2 tasks parallel
        
        urgent_tasks = [
            {'task_id': t.task_id, 'deadline': t.deadline, 'duration': t.duration}
            for t in self.tasks if t.deadline < t.duration * 2
        ]
        
        return {
            'min_deadline': min(deadlines),
            'max_deadline': max(deadlines),
            'avg_deadline': sum(deadlines) / len(deadlines),
            'total_work': sum(durations),
            'urgent_tasks': urgent_tasks,
            'urgent_count': len(urgent_tasks),
            'feasibility_estimate': 'GOOD' if len(urgent_tasks) < len(self.tasks) * 0.3 else 'POOR'
        }
    
    def validate_single_task(self, task: Task) -> Tuple[bool, List[str]]:
        """
        Validate a single task (useful for what-if analysis)
        
        Args:
            task: Task to validate
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        if task.duration <= 0:
            errors.append(f"Duration must be positive, got {task.duration}")
        
        if task.deadline <= 0:
            errors.append(f"Deadline must be positive, got {task.deadline}")
        
        if not 1 <= task.priority <= 10:
            errors.append(f"Priority must be 1-10, got {task.priority}")
        
        if task.profit < 0:
            errors.append(f"Profit cannot be negative, got {task.profit}")
        
        if not task.skill_required or task.skill_required.strip() == "":
            errors.append("Skill required cannot be empty")
        
        # Check if skill exists
        available_skills = set()
        for resource in self.resources:
            available_skills.update(resource.skills)
        
        if task.skill_required not in available_skills:
            errors.append(f"Skill '{task.skill_required}' not available in any resource")
        
        return len(errors) == 0, errors