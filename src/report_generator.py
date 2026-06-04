"""
Report generation for schedules and performance
"""

import json
from typing import List, Dict
from datetime import datetime
from tabulate import tabulate

from src.task import Task


class ReportGenerator:
    """Generate various reports from scheduling results"""
    
    def __init__(self, tasks: List[Task]):
        self.tasks = tasks
        self.task_map = {t.task_id: t for t in tasks}
    
    def generate_text_report(self, schedule: List[Dict], missed_tasks: List[Dict], 
                              kpis: Dict, output_path: str):
        """Generate comprehensive text report"""
        
        with open(output_path, 'w', encoding='utf-8') as f:  # Added encoding='utf-8'
            f.write("=" * 80 + "\n")
            f.write("TASK SCHEDULER OPTIMIZATION SYSTEM - REPORT\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
            
            # KPIs
            f.write(self._format_kpis(kpis))
            
            # Scheduled tasks
            f.write("\n" + "=" * 80 + "\n")
            f.write("SCHEDULED TASKS\n")
            f.write("=" * 80 + "\n\n")
            f.write(self._format_schedule_table(schedule))
            
            # Missed tasks
            if missed_tasks:
                f.write("\n" + "=" * 80 + "\n")
                f.write("MISSED TASKS\n")
                f.write("=" * 80 + "\n\n")
                f.write(self._format_missed_table(missed_tasks))
            
            # Detailed timeline
            f.write("\n" + "=" * 80 + "\n")
            f.write("DETAILED TIMELINE\n")
            f.write("=" * 80 + "\n\n")
            f.write(self._format_timeline(schedule))
    
    def _format_kpis(self, kpis: Dict) -> str:
        """Format KPIs as string"""
        lines = []
        lines.append("PERFORMANCE METRICS")
        lines.append("-" * 40)
        
        s = kpis['summary']
        lines.append(f"Tasks Completed: {s['completed_tasks']}/{s['total_tasks']} ({s['completion_rate']}%)")
        lines.append(f"On-Time Completion: {s['on_time_count']}/{s['completed_tasks']} ({s['on_time_rate']}%)")
        
        p = kpis['profit']
        lines.append(f"Profit Earned: {p['total_earned']}/{p['total_potential']} ({p['efficiency_percentage']}%)")
        
        l = kpis['lateness']
        lines.append(f"Total Lateness: {l['total_lateness_hours']} hours")
        lines.append(f"Average Lateness: {l['average_lateness_hours']} hours")
        
        lines.append(f"\nResource Utilization:")
        for rid, hours in kpis['utilization'].items():
            lines.append(f"  {rid}: {hours} hours")
        
        return '\n'.join(lines)
    
    def _format_schedule_table(self, schedule: List[Dict]) -> str:
        """Format schedule as a table"""
        table_data = []
        for s in sorted(schedule, key=lambda x: (x['resource_id'], x['start_time'])):
            # Use text symbols instead of Unicode checkmarks
            on_time_status = "YES" if s['completed_on_time'] else "NO"
            table_data.append([
                s['task_id'],
                s['task_name'],
                s['resource_id'],
                s['start_time'],
                s['end_time'],
                s['duration'],
                s['deadline'],
                on_time_status,  # Changed from '✓' to 'YES'
                s['profit_earned']
            ])
        
        headers = ['Task ID', 'Name', 'Resource', 'Start', 'End', 'Dur', 'Deadline', 'On Time', 'Profit']
        return tabulate(table_data, headers=headers, tablefmt='grid')
    
    def _format_missed_table(self, missed_tasks: List[Dict]) -> str:
        """Format missed tasks as a table"""
        table_data = []
        for m in missed_tasks:
            table_data.append([
                m['task_id'],
                m['task_name'],
                m['deadline'],
                m['priority'],
                m['profit_lost'],
                m.get('reason', 'N/A')
            ])
        
        headers = ['Task ID', 'Name', 'Deadline', 'Priority', 'Profit Lost', 'Reason']
        return tabulate(table_data, headers=headers, tablefmt='grid')
    
    def _format_timeline(self, schedule: List[Dict]) -> str:
        """Format detailed timeline"""
        lines = []
        schedule_by_resource = {}
        
        for s in schedule:
            rid = s['resource_id']
            if rid not in schedule_by_resource:
                schedule_by_resource[rid] = []
            schedule_by_resource[rid].append(s)
        
        for rid, tasks in schedule_by_resource.items():
            lines.append(f"\nResource: {rid} ({tasks[0]['resource_name']})")
            lines.append("-" * 50)
            
            for task in sorted(tasks, key=lambda x: x['start_time']):
                status = "ON TIME" if task['completed_on_time'] else "LATE"
                lines.append(f"  {task['start_time']:2d}-{task['end_time']:2d}: {task['task_id']} "
                            f"({task['task_name']}) - {status}")
        
        return '\n'.join(lines)
    
    def generate_json_report(self, schedule: List[Dict], missed_tasks: List[Dict],
                              kpis: Dict, output_path: str):
        """Generate JSON format report"""
        report = {
            'generated_at': datetime.now().isoformat(),
            'kpis': kpis,
            'scheduled_tasks': schedule,
            'missed_tasks': missed_tasks,
            'summary': {
                'total_scheduled': len(schedule),
                'total_missed': len(missed_tasks),
                'total_tasks': len(self.tasks)
            }
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:  # Added encoding='utf-8'
            json.dump(report, f, indent=2)