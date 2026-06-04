# Task Scheduler Optimization System

## 📌 Project Overview

A complete constraint-aware scheduling system that assigns tasks to resources while minimizing lateness and maximizing profit. Implements both greedy (priority queue) and optimal (CP-SAT) scheduling algorithms.

### Problem Solved
Organizations waste millions due to poor scheduling - missed deadlines, idle resources, and overtime costs. This system solves:
- Which task to do first?
- Who should do it?
- When should it start?
- How to handle dependencies and constraints?

## 🚀 Features

- ✅ Priority queue (heap) based greedy scheduling
- ✅ Task dependencies (DAG) handling
- ✅ Resource skills and shift constraints
- ✅ Deadline and profit optimization
- ✅ CSV input/output for easy data management
- ✅ Performance metrics and KPIs
- ✅ Timeline visualization
- ✅ REST API (FastAPI) for web integration
- ✅ Comprehensive reporting (TXT, CSV, JSON)

## 📊 DSA Concepts Used

| Concept | Application |
|---------|-------------|
| Heap/Priority Queue | Task selection by priority/profit |
| Topological Sort | Handling task dependencies |
| Greedy Algorithm | Earliest deadline first scheduling |
| Graph (DAG) | Dependency management |
| Sorting | Task ordering by deadlines |

## 📁 Project Structure
```
Task-Scheduler-Optimization-System/
├── data/ # CSV input files
├── src/ # Source code
├── images/ 
│ ├── task.py # Task class
│ ├── resource.py # Resource class
│ ├── scheduler_greedy.py # Greedy scheduler
│ └── scheduler_cpsat.py
│ ├── validator.py # Input validation
│ ├── metrics.py # KPI calculations
│ ├── report_generator.py
│ └── utils.py
│ └── validator.py
├── outputs/ # Generated reports
├── main.py # CLI entry point
├── app.py # FastAPI server
└── requirements.txt # Dependencies
```

## 🛠️ Installation

### Prerequisites
- Python 3.9 or higher
- pip package manager

### Setup

```bash
# Clone or create project
mkdir Task-Scheduler-Optimization-System
cd Task-Scheduler-Optimization-System

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create sample data
python main.py --sample
🎮 Usage
CLI Mode (Primary)
bash
# Run with sample data
python main.py

# Run with custom files
python main.py --tasks data/my_tasks.csv --resources data/my_resources.csv

# Run with custom time horizon
python main.py --horizon 96

# Skip timeline visualization
python main.py --no-timeline
Web API Mode (Optional)
bash
# Start FastAPI server
python app.py
```

# API endpoints (visit http://localhost:8000/docs)
POST /schedule - Run scheduler
GET  /skills   - Get skill coverage
GET  /health   - Health check

# 📝 Sample Input Format
tasks.csv

task_id,name,duration,deadline,priority,profit,skill_required,dependencies
T1,Design DB,4,24,5,100,backend,
T2,Implement API,6,32,8,200,backend,T1
T3,Write Tests,3,20,7,150,qa,T1

resources.csv

resource_id,name,skills,shift_start,shift_end,max_hours_per_day
R1,Alice,backend|database,9,17,8
R2,Bob,frontend|ui,9,17,8
R3,Charlie,qa|testing,10,18,8

# 📈 Sample Output
╔══════════════════════════════════════════════════════════════════════╗
║     TASK SCHEDULER OPTIMIZATION SYSTEM                               ║
╚══════════════════════════════════════════════════════════════════════╝

- 📊 TASK COMPLETION:
   Total Tasks: 10
   Completed: 8 (80.0%)
   Missed: 2
   On-Time: 7 (87.5%)

- 💰 PROFIT ANALYSIS:
   Potential Profit: 1820
   Earned Profit: 1520
   Efficiency: 83.52%

- ⏰ LATENESS METRICS:
   Total Lateness: 8 hours
   Average Lateness: 4.0 hours

# 🎯 Performance Metrics
- Completion Rate: % of tasks scheduled
- On-Time Rate: % completed before deadline
- Profit Efficiency: % of potential profit earned
- Resource Utilization: Hours per resource
- Lateness Metrics: Total, average, max lateness


# 🎓 Learning Outcomes
By completing this project, you'll demonstrate:

- Heap/Priority Queue implementation for real-time task selection
- Greedy Algorithm design for scheduling optimization
- Topological Sort for dependency resolution
- Object-Oriented Design for task/resource modeling
- Performance Metrics calculation and analysis
- API Development with FastAPI
- File I/O and report generation