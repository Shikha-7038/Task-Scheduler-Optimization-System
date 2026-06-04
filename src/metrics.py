"""
Performance metrics and KPI calculations
"""

from typing import List, Dict
from collections import defaultdict
from src.task import Task


class MetricsCalculator:
    """Calculate performance metrics for scheduled tasks"""
    
    def __init__(self, tasks: List[Task]):
        self.tasks = tasks
        self.task_map = {t.task_id: t for t in tasks}
    
    def calculate_kpis(self, schedule: List[Dict], missed_tasks: List[Dict]) -> Dict:
        """
        Calculate all KPIs from schedule
        
        Returns dictionary with:
        - total_tasks, completed_tasks, missed_tasks_count
        - completion_rate, on_time_rate
        - total_profit_earned, total_profit_lost, total_potential_profit
        - total_lateness, average_lateness
        - resource_utilization
        - priority_completion_stats
        """
        completed_task_ids = {s['task_id'] for s in schedule}
        
        total_tasks = len(self.tasks)
        completed_count = len(completed_task_ids)
        missed_count = len(missed_tasks)
        
        # On-time calculation
        on_time_count = sum(1 for s in schedule if s['completed_on_time'])
        
        # Profit calculation
        total_profit_earned = sum(s['profit_earned'] for s in schedule)
        total_potential_profit = sum(t.profit for t in self.tasks)
        total_profit_lost = total_potential_profit - total_profit_earned
        
        # Lateness calculation
        lateness_values = []
        for s in schedule:
            if not s['completed_on_time']:
                lateness = s['end_time'] - s['deadline']
                lateness_values.append(lateness)
        
        total_lateness = sum(lateness_values)
        avg_lateness = total_lateness / len(lateness_values) if lateness_values else 0
        
        # Resource utilization
        resource_utilization = defaultdict(float)
        resource_total_time = defaultdict(float)
        
        for s in schedule:
            rid = s['resource_id']
            resource_utilization[rid] += s['duration']
        
        # Priority breakdown
        priority_stats = defaultdict(lambda: {'total': 0, 'completed': 0, 'on_time': 0})
        for task in self.tasks:
            priority_stats[task.priority]['total'] += 1
            if task.task_id in completed_task_ids:
                priority_stats[task.priority]['completed'] += 1
        
        for s in schedule:
            task = self.task_map[s['task_id']]
            if s['completed_on_time']:
                priority_stats[task.priority]['on_time'] += 1
        
        kpis = {
            'summary': {
                'total_tasks': total_tasks,
                'completed_tasks': completed_count,
                'missed_tasks': missed_count,
                'completion_rate': round(completed_count / total_tasks * 100, 2) if total_tasks > 0 else 0,
                'on_time_rate': round(on_time_count / completed_count * 100, 2) if completed_count > 0 else 0,
                'on_time_count': on_time_count,
            },
            'profit': {
                'total_earned': total_profit_earned,
                'total_lost': total_profit_lost,
                'total_potential': total_potential_profit,
                'efficiency_percentage': round(total_profit_earned / total_potential_profit * 100, 2) if total_potential_profit > 0 else 0
            },
            'lateness': {
                'total_lateness_hours': total_lateness,
                'average_lateness_hours': round(avg_lateness, 2),
                'tasks_late_count': len(lateness_values),
                'max_lateness_hours': max(lateness_values) if lateness_values else 0
            },
            'utilization': dict(resource_utilization),
            'priority_breakdown': dict(priority_stats)
        }
        
        return kpis
    
    def generate_performance_summary(self, kpis: Dict) -> str:
        """Generate human-readable performance summary"""
        summary = []
        summary.append("=" * 60)
        summary.append("PERFORMANCE METRICS SUMMARY")
        summary.append("=" * 60)
        
        # Task completion
        s = kpis['summary']
        summary.append(f"\n📊 TASK COMPLETION:")
        summary.append(f"   Total Tasks: {s['total_tasks']}")
        summary.append(f"   Completed: {s['completed_tasks']} ({s['completion_rate']}%)")
        summary.append(f"   Missed: {s['missed_tasks']}")
        summary.append(f"   On-Time: {s['on_time_count']} ({s['on_time_rate']}%)")
        
        # Profit
        p = kpis['profit']
        summary.append(f"\n💰 PROFIT ANALYSIS:")
        summary.append(f"   Potential Profit: {p['total_potential']}")
        summary.append(f"   Earned Profit: {p['total_earned']}")
        summary.append(f"   Lost Profit: {p['total_lost']}")
        summary.append(f"   Efficiency: {p['efficiency_percentage']}%")
        
        # Lateness
        l = kpis['lateness']
        summary.append(f"\n⏰ LATENESS METRICS:")
        summary.append(f"   Total Lateness: {l['total_lateness_hours']} hours")
        summary.append(f"   Average Lateness: {l['average_lateness_hours']} hours")
        summary.append(f"   Tasks Late: {l['tasks_late_count']}")
        summary.append(f"   Maximum Lateness: {l['max_lateness_hours']} hours")
        
        # Resource utilization
        summary.append(f"\n🔧 RESOURCE UTILIZATION (hours):")
        for resource, hours in kpis['utilization'].items():
            summary.append(f"   {resource}: {hours} hours")
        
        # Priority breakdown
        summary.append(f"\n⭐ PRIORITY BREAKDOWN:")
        for priority in sorted(kpis['priority_breakdown'].keys(), reverse=True):
            stats = kpis['priority_breakdown'][priority]
            comp_rate = (stats['completed'] / stats['total'] * 100) if stats['total'] > 0 else 0
            summary.append(f"   Priority {priority}: {stats['completed']}/{stats['total']} completed ({comp_rate:.0f}%)")
        
        summary.append("\n" + "=" * 60)
        
        return '\n'.join(summary)