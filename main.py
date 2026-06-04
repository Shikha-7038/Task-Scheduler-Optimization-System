#!/usr/bin/env python3
"""
Task Scheduler Optimization System - Main Entry Point

This is the complete CLI application that:
1. Reads tasks and resources from CSV files
2. Validates the input
3. Runs greedy scheduling algorithm
4. Generates reports and visualizations
"""

import os
import sys
import argparse
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.task import Task
from src.resource import Resource
from src.scheduler_greedy import PriorityQueueScheduler
from src.validator import TaskValidator
from src.metrics import MetricsCalculator
from src.report_generator import ReportGenerator
from src.utils import (
    read_tasks_from_csv, 
    read_resources_from_csv,
    write_schedule_to_csv,
    write_missed_tasks_to_csv,
    print_timeline,
    validate_dependencies
)


def ensure_directories():
    """Create necessary directories if they don't exist"""
    dirs = ['outputs', 'data']
    for d in dirs:
        os.makedirs(d, exist_ok=True)


def create_sample_data():
    """Create sample CSV files if they don't exist"""
    
    # Sample tasks CSV
    tasks_path = 'data/tasks.csv'
    if not os.path.exists(tasks_path):
        sample_tasks = """task_id,name,duration,deadline,priority,profit,skill_required,dependencies
T1,Design Database,4,24,5,100,backend,
T2,Implement API,6,32,8,200,backend,T1
T3,Write Tests,3,20,7,150,qa,T1
T4,Create UI,5,30,6,180,frontend,
T5,Integration,4,40,9,250,backend,T2|T3
T6,Documentation,2,50,4,80,writing,
T7,Deployment,3,48,10,300,devops,T5|T4
T8,Code Review,2,24,6,120,backend,T2
T9,Fix Bugs,4,36,7,140,qa,T3
T10,Performance Test,3,45,5,100,qa,T5"""
        
        with open(tasks_path, 'w') as f:
            f.write(sample_tasks)
        print(f"✓ Created sample tasks file: {tasks_path}")
    
    # Sample resources CSV
    resources_path = 'data/resources.csv'
    if not os.path.exists(resources_path):
        sample_resources = """resource_id,name,skills,shift_start,shift_end,max_hours_per_day
R1,Alice,backend|database,9,17,8
R2,Bob,frontend|ui,9,17,8
R3,Charlie,qa|testing,10,18,8
R4,Diana,devops|backend,9,17,8
R5,Eve,writing|documentation,10,16,6"""
        
        with open(resources_path, 'w') as f:
            f.write(sample_resources)
        print(f"✓ Created sample resources file: {resources_path}")


def print_banner():
    """Print application banner"""
    banner = """
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║     TASK SCHEDULER OPTIMIZATION SYSTEM                               ║
║     Greedy Algorithm with Priority Queue                             ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_task_summary(tasks, resources):
    """Print summary of loaded tasks and resources"""
    print("\n" + "=" * 60)
    print("INPUT SUMMARY")
    print("=" * 60)
    
    print(f"\n📋 TASKS ({len(tasks)} total):")
    print(f"   {'ID':<6} {'Name':<20} {'Dur':<5} {'Deadline':<10} {'Priority':<8} {'Profit':<8} {'Skill':<12}")
    print(f"   {'-'*6} {'-'*20} {'-'*5} {'-'*10} {'-'*8} {'-'*8} {'-'*12}")
    
    for task in tasks:
        print(f"   {task.task_id:<6} {task.name:<20} {task.duration:<5} {task.deadline:<10} "
              f"{task.priority:<8} {task.profit:<8} {task.skill_required:<12}")
    
    print(f"\n🔧 RESOURCES ({len(resources)} total):")
    print(f"   {'ID':<6} {'Name':<12} {'Skills':<25} {'Shift':<12} {'Max Hrs':<8}")
    print(f"   {'-'*6} {'-'*12} {'-'*25} {'-'*12} {'-'*8}")
    
    for resource in resources:
        skills_str = ', '.join(resource.skills)
        shift_str = f"{resource.shift_start}-{resource.shift_end}"
        print(f"   {resource.resource_id:<6} {resource.name:<12} {skills_str:<25} {shift_str:<12} {resource.max_hours_per_day:<8}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Task Scheduler Optimization System')
    parser.add_argument('--tasks', type=str, default='data/tasks.csv', 
                        help='Path to tasks CSV file')
    parser.add_argument('--resources', type=str, default='data/resources.csv',
                        help='Path to resources CSV file')
    parser.add_argument('--horizon', type=int, default=72,
                        help='Time horizon in hours')
    parser.add_argument('--no-timeline', action='store_true',
                        help='Skip printing timeline')
    parser.add_argument('--sample', action='store_true',
                        help='Create sample data files')
    
    args = parser.parse_args()
    
    print_banner()
    
    # Ensure directories exist
    ensure_directories()
    
    # Create sample data if requested or if files don't exist
    if args.sample:
        create_sample_data()
        return
    
    # Check if files exist
    if not os.path.exists(args.tasks):
        print(f"❌ Error: Tasks file not found: {args.tasks}")
        print("   Run with --sample to create sample data")
        return
    
    if not os.path.exists(args.resources):
        print(f"❌ Error: Resources file not found: {args.resources}")
        print("   Run with --sample to create sample data")
        return
    
    # Load data
    print("\n📂 Loading data...")
    try:
        tasks = read_tasks_from_csv(args.tasks)
        resources = read_resources_from_csv(args.resources)
        print(f"✓ Loaded {len(tasks)} tasks and {len(resources)} resources")
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return
    
    # Print summary
    print_task_summary(tasks, resources)
    
    # Validate dependencies
    print("\n🔍 Validating dependencies...")
    deps_valid, deps_errors = validate_dependencies(tasks)
    if not deps_valid:
        print("❌ Dependency validation failed:")
        for error in deps_errors:
            print(f"   - {error}")
        return
    print("✓ Dependencies valid")
    
    # Validate tasks and resources
    print("\n🔍 Validating tasks and resources...")
    validator = TaskValidator(tasks, resources)
    is_valid, errors, warnings = validator.validate_all()
    
    for warning in warnings:
        print(f"⚠ Warning: {warning}")
    
    if not is_valid:
        print("❌ Validation failed:")
        for error in errors:
            print(f"   - {error}")
        return
    print("✓ Validation passed")
    
    # Run scheduler
    print("\n🚀 Running Priority Queue Scheduler...")
    scheduler = PriorityQueueScheduler(tasks, resources, horizon=args.horizon)
    scheduled, missed = scheduler.schedule()
    
    print(f"✓ Scheduling complete!")
    print(f"   Scheduled: {len(scheduled)} tasks")
    print(f"   Missed: {len(missed)} tasks")
    
    # Calculate metrics
    print("\n📊 Calculating performance metrics...")
    calculator = MetricsCalculator(tasks)
    kpis = calculator.calculate_kpis(scheduled, missed)
    
    # Print performance summary
    summary = calculator.generate_performance_summary(kpis)
    print(summary)
    
    # Generate outputs
    print("\n💾 Generating reports...")
    
    # Save schedule CSV
    schedule_path = 'outputs/optimized_schedule.csv'
    write_schedule_to_csv(scheduled, schedule_path)
    print(f"✓ Schedule saved: {schedule_path}")
    
    # Save missed tasks CSV
    if missed:
        missed_path = 'outputs/missed_tasks.csv'
        write_missed_tasks_to_csv(missed, missed_path)
        print(f"✓ Missed tasks saved: {missed_path}")
    
    # Generate text report
    report_gen = ReportGenerator(tasks)
    report_path = 'outputs/performance_report.txt'
    report_gen.generate_text_report(scheduled, missed, kpis, report_path)
    print(f"✓ Performance report saved: {report_path}")
    
    # Generate JSON report
    json_path = 'outputs/execution_timeline.json'
    report_gen.generate_json_report(scheduled, missed, kpis, json_path)
    print(f"✓ JSON report saved: {json_path}")
    
    # Print timeline
    if not args.no_timeline:
        print_timeline(scheduled, horizon=args.horizon)
    
    # Final summary
    print("\n" + "=" * 60)
    print("SCHEDULING COMPLETE - FINAL SUMMARY")
    print("=" * 60)
    print(f"\n✅ Completed: {len(scheduled)}/{len(tasks)} tasks")
    print(f"💰 Profit Earned: {kpis['profit']['total_earned']}/{kpis['profit']['total_potential']}")
    print(f"⏰ On-Time Rate: {kpis['summary']['on_time_rate']}%")
    print(f"\n📁 All outputs saved in 'outputs/' directory")
    print("\n✨ Done!")


if __name__ == "__main__":
    main()