"""
Generate chart images from scheduling results
Saves charts to images/ folder for GitHub documentation
"""

import os
import sys
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from datetime import datetime
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.utils import read_tasks_from_csv, read_resources_from_csv
from src.scheduler_greedy import PriorityQueueScheduler
from src.metrics import MetricsCalculator

# Set font for better looking charts
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.size'] = 12
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['savefig.bbox'] = 'tight'


def ensure_images_folder():
    """Create images folder if it doesn't exist"""
    if not os.path.exists('images'):
        os.makedirs('images')
        print("✓ Created images folder")


def chart_1_task_completion_status(scheduled, missed, total_tasks, save_path):
    """Chart 1: Pie chart showing task completion status"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    completed = len(scheduled)
    missed_count = len(missed)
    
    # On-time vs Late breakdown
    on_time = sum(1 for t in scheduled if t['completed_on_time'])
    late = completed - on_time
    
    sizes = [on_time, late, missed_count]
    labels = [f'On Time\n({on_time} tasks)', 
              f'Late\n({late} tasks)', 
              f'Missed\n({missed_count} tasks)']
    colors = ['#10b981', '#f59e0b', '#ef4444']
    explode = (0.05, 0.05, 0.05)
    
    wedges, texts, autotexts = ax.pie(sizes, explode=explode, labels=labels, colors=colors,
                                        autopct='%1.1f%%', shadow=True, startangle=90,
                                        textprops={'fontsize': 12, 'fontweight': 'bold'})
    
    # Style the percentage text
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')
        autotext.set_fontsize(14)
    
    ax.set_title(f'Task Completion Status\nTotal Tasks: {total_tasks}', 
                 fontsize=16, fontweight='bold', pad=20)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Saved: {save_path}")


def chart_2_resource_utilization(scheduled, resources, save_path):
    """Chart 2: Bar chart showing resource utilization hours"""
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Calculate hours per resource
    resource_hours = {}
    resource_names = {}
    for r in resources:
        resource_hours[r.resource_id] = 0
        resource_names[r.resource_id] = r.name
    
    for task in scheduled:
        rid = task['resource_id']
        resource_hours[rid] = resource_hours.get(rid, 0) + task['duration']
    
    # Sort by hours
    sorted_resources = sorted(resource_hours.items(), key=lambda x: x[1], reverse=True)
    res_ids = [r[0] for r in sorted_resources]
    hours = [r[1] for r in sorted_resources]
    colors = plt.cm.viridis(np.linspace(0.2, 0.8, len(res_ids)))
    
    bars = ax.bar(res_ids, hours, color=colors, edgecolor='black', linewidth=1.5)
    
    # Add value labels on top of bars
    for bar, hour in zip(bars, hours):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                f'{hour}h', ha='center', va='bottom', fontweight='bold', fontsize=11)
    
    ax.set_xlabel('Resource ID', fontsize=14, fontweight='bold')
    ax.set_ylabel('Hours Worked', fontsize=14, fontweight='bold')
    ax.set_title('Resource Utilization Hours', fontsize=16, fontweight='bold', pad=20)
    ax.set_ylim(0, max(hours) + 5)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    # Add legend with resource names
    legend_elements = [mpatches.Patch(color=colors[i], label=f'{res_ids[i]}: {resource_names.get(res_ids[i], "")}')
                       for i in range(len(res_ids))]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=10)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Saved: {save_path}")


def chart_3_profit_analysis(kpis, save_path):
    """Chart 3: Bar chart showing profit earned vs lost"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    earned = kpis['profit']['total_earned']
    lost = kpis['profit']['total_lost']
    potential = kpis['profit']['total_potential']
    
    categories = ['Earned', 'Lost', 'Potential']
    values = [earned, lost, potential]
    colors = ['#10b981', '#ef4444', '#667eea']
    
    bars = ax.bar(categories, values, color=colors, edgecolor='black', linewidth=2, width=0.6)
    
    # Add value labels
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                f'{value}', ha='center', va='bottom', fontweight='bold', fontsize=14)
    
    ax.set_ylabel('Profit Amount', fontsize=14, fontweight='bold')
    ax.set_title(f'Profit Analysis\nEfficiency: {kpis["profit"]["efficiency_percentage"]:.1f}%', 
                 fontsize=16, fontweight='bold', pad=20)
    ax.set_ylim(0, potential + 50)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Saved: {save_path}")


def chart_4_priority_completion(kpis, save_path):
    """Chart 4: Horizontal bar chart of completion by priority"""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    priority_data = kpis['priority_breakdown']
    
    priorities = []
    completion_rates = []
    
    for priority in sorted(priority_data.keys(), reverse=True):
        stats = priority_data[priority]
        if stats['total'] > 0:
            priorities.append(f'Priority {priority}')
            rate = (stats['completed'] / stats['total']) * 100
            completion_rates.append(rate)
    
    # Create horizontal bar chart
    y_pos = np.arange(len(priorities))
    colors = plt.cm.RdYlGn(np.array(completion_rates) / 100)
    
    bars = ax.barh(y_pos, completion_rates, color=colors, edgecolor='black', linewidth=1.5)
    
    # Add value labels
    for bar, rate in zip(bars, completion_rates):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height()/2,
                f'{rate:.1f}%', va='center', fontweight='bold', fontsize=11)
    
    ax.set_yticks(y_pos)
    ax.set_yticklabels(priorities)
    ax.set_xlabel('Completion Rate (%)', fontsize=14, fontweight='bold')
    ax.set_title('Task Completion Rate by Priority', fontsize=16, fontweight='bold', pad=20)
    ax.set_xlim(0, 105)
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    
    # Add color bar
    sm = plt.cm.ScalarMappable(cmap='RdYlGn', norm=plt.Normalize(0, 100))
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, shrink=0.8)
    cbar.set_label('Completion Rate (%)', fontsize=12)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Saved: {save_path}")


def chart_5_deadline_adherence(scheduled, save_path):
    """Chart 5: Scatter plot of deadline vs completion time"""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    task_ids = []
    deadlines = []
    completion_times = []
    colors = []
    
    for task in scheduled:
        task_ids.append(task['task_id'])
        deadlines.append(task['deadline'])
        completion_times.append(task['end_time'])
        
        if task['completed_on_time']:
            colors.append('#10b981')  # Green for on-time
        else:
            colors.append('#ef4444')  # Red for late
    
    # Scatter plot
    x = np.arange(len(task_ids))
    width = 0.35
    
    bars1 = ax.bar(x - width/2, deadlines, width, label='Deadline', color='#667eea', alpha=0.7)
    bars2 = ax.bar(x + width/2, completion_times, width, label='Completion Time', color=colors, alpha=0.7)
    
    ax.set_xlabel('Task ID', fontsize=14, fontweight='bold')
    ax.set_ylabel('Time (hours)', fontsize=14, fontweight='bold')
    ax.set_title('Deadline vs Actual Completion Time', fontsize=16, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(task_ids)
    ax.legend(loc='upper left', fontsize=12)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    # Add a reference line showing on-time threshold
    # (No line needed, just visual comparison)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Saved: {save_path}")


def chart_6_cumulative_completion(scheduled, save_path):
    """Chart 6: Line chart showing cumulative tasks over time"""
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Sort by completion time
    sorted_tasks = sorted(scheduled, key=lambda x: x['end_time'])
    
    times = []
    cumulative = []
    running = 0
    
    for task in sorted_tasks:
        running += 1
        cumulative.append(running)
        times.append(task['end_time'])
    
    # Create step-like line chart
    ax.plot(times, cumulative, 'o-', color='#667eea', linewidth=3, markersize=8, label='Completed Tasks')
    
    # Fill area under curve
    ax.fill_between(times, cumulative, alpha=0.3, color='#667eea')
    
    ax.set_xlabel('Time (hours)', fontsize=14, fontweight='bold')
    ax.set_ylabel('Number of Tasks Completed', fontsize=14, fontweight='bold')
    ax.set_title('Cumulative Task Completion Over Time', fontsize=16, fontweight='bold', pad=20)
    ax.set_xlim(0, max(times) + 2)
    ax.set_ylim(0, len(scheduled) + 1)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.legend(loc='lower right', fontsize=12)
    
    # Add value labels on points
    for time, count in zip(times, cumulative):
        ax.annotate(f'{count}', (time, count), textcoords="offset points", 
                   xytext=(5, 5), ha='center', fontsize=9, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Saved: {save_path}")


def chart_7_schedule_timeline(scheduled, save_path):
    """Chart 7: Gantt chart style timeline"""
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Group by resource
    resources = {}
    for task in scheduled:
        rid = task['resource_id']
        if rid not in resources:
            resources[rid] = []
        resources[rid].append(task)
    
    # Create y-axis labels (resources)
    y_labels = list(resources.keys())
    y_pos = np.arange(len(y_labels))
    
    # Color map for tasks
    colors = plt.cm.tab10(np.linspace(0, 1, len(scheduled)))
    
    for i, (rid, tasks) in enumerate(resources.items()):
        for j, task in enumerate(tasks):
            start = task['start_time']
            duration = task['duration']
            color = '#10b981' if task['completed_on_time'] else '#ef4444'
            
            bar = ax.barh(i, duration, left=start, height=0.6, 
                          color=color, edgecolor='black', linewidth=0.5, alpha=0.8)
            
            # Add task label
            ax.text(start + duration/2, i, task['task_id'], 
                   ha='center', va='center', fontsize=9, fontweight='bold', color='white')
    
    ax.set_yticks(y_pos)
    ax.set_yticklabels(y_labels)
    ax.set_xlabel('Time (hours)', fontsize=14, fontweight='bold')
    ax.set_ylabel('Resource', fontsize=14, fontweight='bold')
    ax.set_title('Schedule Timeline (Gantt Chart)', fontsize=16, fontweight='bold', pad=20)
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    
    # Add legend
    on_time_patch = mpatches.Patch(color='#10b981', label='On Time')
    late_patch = mpatches.Patch(color='#ef4444', label='Late')
    ax.legend(handles=[on_time_patch, late_patch], loc='upper right', fontsize=11)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Saved: {save_path}")


def chart_8_skill_distribution(tasks, resources, save_path):
    """Chart 8: Skill requirements vs availability"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Required skills from tasks
    required_skills = {}
    for task in tasks:
        skill = task.skill_required
        required_skills[skill] = required_skills.get(skill, 0) + 1
    
    # Available skills from resources
    available_skills = {}
    for resource in resources:
        for skill in resource.skills:
            available_skills[skill] = available_skills.get(skill, 0) + 1
    
    # Plot required skills
    skills_req = list(required_skills.keys())
    counts_req = list(required_skills.values())
    colors_req = plt.cm.Reds(np.linspace(0.4, 0.9, len(skills_req)))
    
    bars1 = ax1.bar(skills_req, counts_req, color=colors_req, edgecolor='black', linewidth=1.5)
    ax1.set_xlabel('Skill', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Number of Tasks', fontsize=12, fontweight='bold')
    ax1.set_title('Skills Required by Tasks', fontsize=14, fontweight='bold')
    ax1.tick_params(axis='x', rotation=45)
    
    for bar, count in zip(bars1, counts_req):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                str(count), ha='center', va='bottom', fontweight='bold')
    
    # Plot available skills
    skills_avail = list(available_skills.keys())
    counts_avail = list(available_skills.values())
    colors_avail = plt.cm.Greens(np.linspace(0.4, 0.9, len(skills_avail)))
    
    bars2 = ax2.bar(skills_avail, counts_avail, color=colors_avail, edgecolor='black', linewidth=1.5)
    ax2.set_xlabel('Skill', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Number of Resources', fontsize=12, fontweight='bold')
    ax2.set_title('Skills Available in Resources', fontsize=14, fontweight='bold')
    ax2.tick_params(axis='x', rotation=45)
    
    for bar, count in zip(bars2, counts_avail):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                str(count), ha='center', va='bottom', fontweight='bold')
    
    plt.suptitle('Skill Demand vs Supply Analysis', fontsize=16, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Saved: {save_path}")


def generate_all_charts():
    """Generate all chart images"""
    print("\n" + "=" * 60)
    print("📊 GENERATING CHART IMAGES")
    print("=" * 60)
    
    ensure_images_folder()
    
    # Load data
    print("\n📂 Loading data...")
    tasks = read_tasks_from_csv('data/tasks.csv')
    resources = read_resources_from_csv('data/resources.csv')
    print(f"✓ Loaded {len(tasks)} tasks and {len(resources)} resources")
    
    # Run scheduler
    print("\n🚀 Running scheduler...")
    scheduler = PriorityQueueScheduler(tasks, resources, horizon=72)
    scheduled, missed = scheduler.schedule()
    print(f"✓ Scheduled {len(scheduled)} tasks, missed {len(missed)} tasks")
    
    # Calculate metrics
    calculator = MetricsCalculator(tasks)
    kpis = calculator.calculate_kpis(scheduled, missed)
    
    # Generate all charts
    print("\n📈 Generating charts...")
    
    chart_1_task_completion_status(scheduled, missed, len(tasks), 
                                    'images/1_task_completion_status.png')
    
    chart_2_resource_utilization(scheduled, resources, 
                                  'images/2_resource_utilization.png')
    
    chart_3_profit_analysis(kpis, 
                            'images/3_profit_analysis.png')
    
    chart_4_priority_completion(kpis, 
                                 'images/4_priority_completion.png')
    
    chart_5_deadline_adherence(scheduled, 
                                'images/5_deadline_adherence.png')
    
    chart_6_cumulative_completion(scheduled, 
                                   'images/6_cumulative_completion.png')
    
    chart_7_schedule_timeline(scheduled, 
                               'images/7_schedule_timeline.png')
    
    chart_8_skill_distribution(tasks, resources, 
                                'images/8_skill_distribution.png')
    
    print("\n" + "=" * 60)
    print("✅ All charts generated successfully!")
    print("📁 Location: images/ folder")
    print("=" * 60)
    
    # Print summary
    print("\n📋 Generated Images:")
    print("   1. 1_task_completion_status.png - Pie chart of on-time/late/missed")
    print("   2. 2_resource_utilization.png - Bar chart of resource hours")
    print("   3. 3_profit_analysis.png - Profit earned vs lost")
    print("   4. 4_priority_completion.png - Completion rate by priority")
    print("   5. 5_deadline_adherence.png - Deadline vs actual completion")
    print("   6. 6_cumulative_completion.png - Tasks over time")
    print("   7. 7_schedule_timeline.png - Gantt chart timeline")
    print("   8. 8_skill_distribution.png - Skill demand vs supply")


if __name__ == "__main__":
    generate_all_charts()