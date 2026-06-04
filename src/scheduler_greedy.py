"""
Greedy Scheduler using Priority Queue (Heap)
Implements Earliest Deadline First with priority tie-breaking
"""

import heapq
from typing import List, Dict, Tuple, Optional
from collections import defaultdict, deque

from src.task import Task
from src.resource import Resource


class GreedyScheduler:
    """
    Greedy scheduler that makes locally optimal choices
    
    Algorithm:
    1. Topologically sort tasks based on dependencies
    2. For each task, find earliest available resource
    3. Schedule at earliest feasible time
    4. Uses priority queue for resource selection
    """
    
    def __init__(self, tasks: List[Task], resources: List[Resource], horizon: int = 72):
        self.tasks = tasks
        self.resources = resources
        self.horizon = horizon
        self.task_map = {t.task_id: t for t in tasks}
        self.resource_map = {r.resource_id: r for r in resources}
        
        # Track resource availability
        self.resource_available_time = {r.resource_id: 0 for r in resources}
        # Track resource daily usage
        self.resource_daily_usage = defaultdict(lambda: defaultdict(int))
        # Track task completion times
        self.task_completion_time = {}
    
    def schedule(self) -> Tuple[List[Dict], List[Dict]]:
        """
        Run greedy scheduling algorithm
        
        Returns:
            (scheduled_tasks, missed_tasks)
        """
        # Step 1: Get tasks in topological order (respect dependencies)
        ordered_tasks = self._topological_sort()
        
        if ordered_tasks is None:
            print("Error: Circular dependency detected")
            return [], []
        
        # Step 2: Schedule each task
        scheduled = []
        missed = []
        
        for task in ordered_tasks:
            result = self._schedule_task(task)
            if result:
                scheduled.append(result)
                self.task_completion_time[task.task_id] = result['end_time']
            else:
                missed.append({
                    'task_id': task.task_id,
                    'task_name': task.name,
                    'deadline': task.deadline,
                    'priority': task.priority,
                    'profit_lost': task.profit,
                    'reason': 'No feasible slot found'
                })
        
        return scheduled, missed
    
    def _topological_sort(self) -> Optional[List[Task]]:
        """
        Topological sort respecting dependencies
        Uses Kahn's algorithm with priority queue for tie-breaking
        """
        # Build adjacency list and indegree count
        indegree = defaultdict(int)
        adjacency = defaultdict(list)
        
        for task in self.tasks:
            for dep in task.dependencies:
                adjacency[dep].append(task.task_id)
                indegree[task.task_id] += 1
        
        # Initialize priority queue with tasks having no dependencies
        # Higher priority and earlier deadline come first
        pq = []
        for task in self.tasks:
            if indegree[task.task_id] == 0:
                # Push (-priority, deadline, task_id) for max-heap behavior
                heapq.heappush(pq, (-task.priority, task.deadline, task.task_id))
        
        result = []
        
        while pq:
            neg_priority, deadline, task_id = heapq.heappop(pq)
            task = self.task_map[task_id]
            result.append(task)
            
            for neighbor in adjacency[task_id]:
                indegree[neighbor] -= 1
                if indegree[neighbor] == 0:
                    neighbor_task = self.task_map[neighbor]
                    heapq.heappush(pq, (-neighbor_task.priority, neighbor_task.deadline, neighbor))
        
        # Check for cycle
        if len(result) != len(self.tasks):
            return None
        
        return result
    
    def _schedule_task(self, task: Task) -> Optional[Dict]:
        """
        Find the best time and resource for a single task
        
        Uses earliest available resource strategy
        """
        best_start = None
        best_resource = None
        best_end = float('inf')
        
        # Get earliest time dependencies allow
        earliest_start = 0
        for dep in task.dependencies:
            if dep in self.task_completion_time:
                earliest_start = max(earliest_start, self.task_completion_time[dep])
        
        for resource in self.resources:
            if not resource.can_do_task(task.skill_required):
                continue
            
            # Find earliest start time on this resource
            start_time = max(earliest_start, self.resource_available_time[resource.resource_id])
            
            # Check if within working hours (simplified - no day crossing for now)
            end_time = start_time + task.duration
            
            # Check if within horizon
            if end_time > self.horizon:
                continue
            
            # Check deadline
            if end_time > task.deadline:
                continue
            
            # This resource works
            if end_time < best_end:
                best_end = end_time
                best_start = start_time
                best_resource = resource
        
        if best_resource is None:
            return None
        
        # Update resource availability
        self.resource_available_time[best_resource.resource_id] = best_end
        
        return {
            'task_id': task.task_id,
            'task_name': task.name,
            'resource_id': best_resource.resource_id,
            'resource_name': best_resource.name,
            'start_time': best_start,
            'end_time': best_end,
            'duration': task.duration,
            'deadline': task.deadline,
            'completed_on_time': best_end <= task.deadline,
            'profit_earned': task.profit if best_end <= task.deadline else 0,
            'priority': task.priority
        }


class PriorityQueueScheduler(GreedyScheduler):
    """
    Enhanced greedy scheduler using priority queue for task selection
    This is the main scheduler for the project
    """
    
    def schedule(self) -> Tuple[List[Dict], List[Dict]]:
        """
        Schedule using priority queue approach
        
        Algorithm:
        1. Maintain a ready queue of tasks whose dependencies are satisfied
        2. Always pick highest priority task from ready queue
        3. Schedule on best available resource
        """
        # Track completed tasks and their times
        completed = {}
        ready_tasks = []
        
        # Track dependencies count
        remaining_deps = {}
        adjacency = defaultdict(list)
        
        for task in self.tasks:
            remaining_deps[task.task_id] = len(task.dependencies)
            for dep in task.dependencies:
                adjacency[dep].append(task.task_id)
        
        # Add initial ready tasks (no dependencies)
        for task in self.tasks:
            if remaining_deps[task.task_id] == 0:
                # Push (-profit, -priority, deadline, task) for max-heap
                heapq.heappush(ready_tasks, 
                              (-task.profit, -task.priority, task.deadline, task))
        
        scheduled = []
        missed = []
        
        # Resource availability tracking
        resource_next_free = {r.resource_id: 0 for r in self.resources}
        
        while ready_tasks:
            # Get highest priority/ profit task
            neg_profit, neg_priority, deadline, task = heapq.heappop(ready_tasks)
            
            # Find best resource for this task
            best_result = self._find_best_resource_for_task(
                task, resource_next_free, completed
            )
            
            if best_result:
                scheduled.append(best_result)
                completed[task.task_id] = best_result['end_time']
                resource_next_free[best_result['resource_id']] = best_result['end_time']
                
                # Update dependencies of dependent tasks
                for dependent in adjacency[task.task_id]:
                    remaining_deps[dependent] -= 1
                    if remaining_deps[dependent] == 0:
                        dep_task = self.task_map[dependent]
                        heapq.heappush(ready_tasks,
                                      (-dep_task.profit, -dep_task.priority, 
                                       dep_task.deadline, dep_task))
            else:
                missed.append({
                    'task_id': task.task_id,
                    'task_name': task.name,
                    'deadline': task.deadline,
                    'priority': task.priority,
                    'profit_lost': task.profit,
                    'reason': 'No feasible resource/ slot'
                })
        
        return scheduled, missed
    
    def _find_best_resource_for_task(self, task: Task, resource_next_free: Dict, 
                                      completed: Dict) -> Optional[Dict]:
        """Find best resource for a task"""
        
        # Get earliest time from dependencies
        earliest_start = 0
        for dep in task.dependencies:
            if dep in completed:
                earliest_start = max(earliest_start, completed[dep])
        
        best_resource = None
        best_start = None
        best_end = float('inf')
        
        for resource in self.resources:
            if not resource.can_do_task(task.skill_required):
                continue
            
            start_time = max(earliest_start, resource_next_free[resource.resource_id])
            end_time = start_time + task.duration
            
            if end_time > self.horizon:
                continue
            if end_time > task.deadline:
                continue
            
            # Prefer earlier completion
            if end_time < best_end:
                best_end = end_time
                best_start = start_time
                best_resource = resource
        
        if best_resource is None:
            return None
        
        return {
            'task_id': task.task_id,
            'task_name': task.name,
            'resource_id': best_resource.resource_id,
            'resource_name': best_resource.name,
            'start_time': best_start,
            'end_time': best_end,
            'duration': task.duration,
            'deadline': task.deadline,
            'completed_on_time': best_end <= task.deadline,
            'profit_earned': task.profit if best_end <= task.deadline else 0,
            'priority': task.priority
        }