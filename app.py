"""
FastAPI Web Service for Task Scheduler with Charts & Visualizations
Fixed-size charts that don't resize with zoom
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict
import uvicorn
import os
import json

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.task import Task
from src.resource import Resource
from src.scheduler_greedy import PriorityQueueScheduler
from src.metrics import MetricsCalculator
from src.utils import read_tasks_from_csv, read_resources_from_csv

app = FastAPI(title="Task Scheduler API", 
              description="Optimization system for task scheduling with visualizations",
              version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ScheduleRequest(BaseModel):
    tasks_file: str = "data/tasks.csv"
    resources_file: str = "data/resources.csv"
    horizon: int = 72


@app.get("/")
async def get_dashboard():
    """Serve the main dashboard HTML"""
    return HTMLResponse(DASHBOARD_HTML)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/schedule")
async def run_schedule(request: ScheduleRequest):
    """Run scheduler and return full data including chart-ready format"""
    try:
        if not os.path.exists(request.tasks_file):
            raise HTTPException(status_code=404, detail=f"Tasks file not found")
        
        tasks = read_tasks_from_csv(request.tasks_file)
        resources = read_resources_from_csv(request.resources_file)
        
        scheduler = PriorityQueueScheduler(tasks, resources, horizon=request.horizon)
        scheduled, missed = scheduler.schedule()
        
        calculator = MetricsCalculator(tasks)
        kpis = calculator.calculate_kpis(scheduled, missed)
        
        # Prepare chart-ready data
        chart_data = prepare_chart_data(scheduled, missed, kpis, tasks, resources)
        
        return JSONResponse(content={
            "scheduled_tasks": scheduled,
            "missed_tasks": missed,
            "kpis": kpis,
            "chart_data": chart_data
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/skills")
async def get_skill_coverage():
    """Get skill coverage report"""
    try:
        tasks = read_tasks_from_csv("data/tasks.csv")
        resources = read_resources_from_csv("data/resources.csv")
        
        available_skills = set()
        skill_to_resources = {}
        
        for resource in resources:
            for skill in resource.skills:
                available_skills.add(skill)
                if skill not in skill_to_resources:
                    skill_to_resources[skill] = []
                skill_to_resources[skill].append(resource.resource_id)
        
        required_skills = {t.skill_required for t in tasks}
        missing_skills = required_skills - available_skills
        
        return {
            "available_skills": list(available_skills),
            "required_skills": list(required_skills),
            "missing_skills": list(missing_skills),
            "skill_coverage": skill_to_resources,
            "is_feasible": len(missing_skills) == 0
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def prepare_chart_data(scheduled, missed, kpis, tasks, resources):
    """Prepare data specifically for charts"""
    
    # Timeline data for Gantt chart
    timeline_data = []
    for task in scheduled:
        timeline_data.append({
            "task_id": task["task_id"],
            "task_name": task["task_name"],
            "resource": task["resource_id"],
            "start": task["start_time"],
            "end": task["end_time"],
            "duration": task["duration"],
            "deadline": task["deadline"],
            "on_time": task["completed_on_time"]
        })
    
    # Resource utilization pie chart data
    resource_util = {}
    for task in scheduled:
        rid = task["resource_id"]
        resource_util[rid] = resource_util.get(rid, 0) + task["duration"]
    
    resource_labels = list(resource_util.keys())
    resource_values = list(resource_util.values())
    
    # Priority distribution
    priority_counts = {i: 0 for i in range(1, 11)}
    for task in tasks:
        priority_counts[task.priority] = priority_counts.get(task.priority, 0) + 1
    
    # On-time vs Late
    on_time_count = sum(1 for t in scheduled if t["completed_on_time"])
    late_count = len(scheduled) - on_time_count
    
    # Task completion over time (cumulative)
    sorted_by_end = sorted(scheduled, key=lambda x: x["end_time"])
    cumulative_tasks = []
    cumulative_times = []
    running = 0
    for task in sorted_by_end:
        running += 1
        cumulative_tasks.append(running)
        cumulative_times.append(task["end_time"])
    
    return {
        "timeline": timeline_data,
        "resource_utilization": {
            "labels": resource_labels,
            "values": resource_values,
            "total_hours": sum(resource_values)
        },
        "priority_distribution": {
            "priorities": list(priority_counts.keys()),
            "counts": list(priority_counts.values())
        },
        "completion_status": {
            "on_time": on_time_count,
            "late": late_count,
            "missed": len(missed),
            "total": len(tasks)
        },
        "cumulative_completion": {
            "times": cumulative_times,
            "tasks": cumulative_tasks
        },
        "profit_breakdown": {
            "earned": kpis["profit"]["total_earned"],
            "lost": kpis["profit"]["total_lost"],
            "potential": kpis["profit"]["total_potential"]
        },
        "deadline_adherence": [
            {"task_id": t["task_id"], "deadline": t["deadline"], "end_time": t["end_time"]}
            for t in scheduled
        ]
    }


# The Complete HTML Dashboard with Fixed-Size Charts
DASHBOARD_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=yes">
    <title>Task Scheduler Dashboard - Complete Visualization</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            width: 100%;
        }

        /* Header */
        .header {
            background: white;
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            text-align: center;
        }

        .header h1 {
            color: #667eea;
            font-size: 2rem;
            margin-bottom: 10px;
        }

        .header p {
            color: #666;
            font-size: 1rem;
        }

        /* Stats Cards */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 20px;
            margin-bottom: 25px;
        }

        .stat-card {
            background: white;
            border-radius: 15px;
            padding: 20px;
            text-align: center;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }

        .stat-card h3 {
            color: #666;
            font-size: 0.85rem;
            margin-bottom: 8px;
        }

        .stat-card .value {
            font-size: 2rem;
            font-weight: bold;
            color: #667eea;
        }

        .stat-card .unit {
            font-size: 0.75rem;
            color: #999;
        }

        /* Control Panel */
        .control-panel {
            background: white;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 25px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }

        .control-group {
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
            align-items: flex-end;
        }

        .control-item {
            flex: 1;
            min-width: 150px;
        }

        .control-item label {
            display: block;
            margin-bottom: 5px;
            color: #666;
            font-weight: 500;
            font-size: 0.85rem;
        }

        .control-item input {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 8px;
            font-size: 0.9rem;
        }

        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 10px 25px;
            border-radius: 8px;
            font-size: 1rem;
            cursor: pointer;
            font-weight: bold;
            width: 100%;
        }

        button:hover {
            opacity: 0.9;
        }

        /* Charts Grid - FIXED SIZE CHARTS */
        .charts-grid {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 25px;
            margin-bottom: 25px;
        }

        .chart-card {
            background: white;
            border-radius: 15px;
            padding: 20px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            width: 450px;
            max-width: 100%;
        }

        .chart-card h3 {
            color: #667eea;
            margin-bottom: 15px;
            font-size: 1rem;
            text-align: center;
        }

        /* FIXED SIZE CHART CONTAINERS - They won't change on zoom */
        .chart-container {
            width: 400px;
            height: 300px;
            margin: 0 auto;
            position: relative;
        }

        canvas {
            width: 100% !important;
            height: 100% !important;
        }

        /* Gantt Chart Section */
        .gantt-section {
            background: white;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 25px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            overflow-x: auto;
        }

        .gantt-section h3 {
            color: #667eea;
            margin-bottom: 15px;
        }

        .gantt-container {
            min-width: 600px;
        }

        .gantt-row {
            margin-bottom: 15px;
        }

        .gantt-label {
            font-weight: bold;
            margin-bottom: 5px;
            color: #555;
        }

        .gantt-bar-container {
            background: #e5e7eb;
            border-radius: 8px;
            height: 36px;
            position: relative;
        }

        .gantt-bar {
            background: linear-gradient(90deg, #10b981, #059669);
            height: 36px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: flex-start;
            padding-left: 10px;
            color: white;
            font-size: 11px;
            position: absolute;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .gantt-bar.late {
            background: linear-gradient(90deg, #f59e0b, #ef4444);
        }

        /* Schedule Table */
        .schedule-section {
            background: white;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 25px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            overflow-x: auto;
        }

        .schedule-section h3 {
            color: #667eea;
            margin-bottom: 15px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            min-width: 600px;
        }

        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #eee;
        }

        th {
            background: #f8f9fa;
            color: #667eea;
            font-weight: 600;
        }

        tr:hover {
            background: #f8f9fa;
        }

        .on-time {
            color: #10b981;
            font-weight: bold;
        }

        .late {
            color: #ef4444;
            font-weight: bold;
        }

        .loading {
            text-align: center;
            padding: 50px;
            color: white;
            font-size: 1.2rem;
        }

        .error {
            background: #fee2e2;
            color: #dc2626;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 20px;
            display: none;
        }

        /* Responsive: On smaller screens, make charts stack vertically */
        @media (max-width: 1000px) {
            .charts-grid {
                flex-direction: column;
                align-items: center;
            }
            .chart-card {
                width: 100%;
                max-width: 450px;
            }
            .chart-container {
                width: 100%;
                max-width: 350px;
                height: 280px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 Task Scheduler Optimization System</h1>
            <p>Constraint-Aware Scheduling with Interactive Visualizations</p>
        </div>

        <div class="stats-grid" id="statsGrid">
            <div class="stat-card"><h3>📊 Total Tasks</h3><div class="value" id="totalTasks">-</div></div>
            <div class="stat-card"><h3>✅ Completed</h3><div class="value" id="completedTasks">-</div></div>
            <div class="stat-card"><h3>⏰ On-Time Rate</h3><div class="value" id="onTimeRate">-<span class="unit">%</span></div></div>
            <div class="stat-card"><h3>💰 Profit Earned</h3><div class="value" id="profitEarned">-</div></div>
            <div class="stat-card"><h3>💸 Profit Lost</h3><div class="value" id="profitLost">-</div></div>
            <div class="stat-card"><h3>📈 Efficiency</h3><div class="value" id="efficiency">-<span class="unit">%</span></div></div>
        </div>

        <div class="control-panel">
            <div class="control-group">
                <div class="control-item">
                    <label>📁 Tasks File</label>
                    <input type="text" id="tasksFile" value="data/tasks.csv">
                </div>
                <div class="control-item">
                    <label>🔧 Resources File</label>
                    <input type="text" id="resourcesFile" value="data/resources.csv">
                </div>
                <div class="control-item">
                    <label>⏱️ Time Horizon (hours)</label>
                    <input type="number" id="horizon" value="72">
                </div>
                <div class="control-item">
                    <label>&nbsp;</label>
                    <button onclick="runScheduler()">🚀 Run Scheduler</button>
                </div>
            </div>
        </div>

        <div class="error" id="errorMessage"></div>

        <div id="chartsSection" style="display: none;">
            <div class="charts-grid">
                <div class="chart-card">
                    <h3>📊 Resource Utilization</h3>
                    <div class="chart-container">
                        <canvas id="resourceChart"></canvas>
                    </div>
                </div>
                <div class="chart-card">
                    <h3>⭐ Task Completion Status</h3>
                    <div class="chart-container">
                        <canvas id="completionChart"></canvas>
                    </div>
                </div>
                <div class="chart-card">
                    <h3>📈 Cumulative Task Completion</h3>
                    <div class="chart-container">
                        <canvas id="cumulativeChart"></canvas>
                    </div>
                </div>
                <div class="chart-card">
                    <h3>💰 Profit Analysis</h3>
                    <div class="chart-container">
                        <canvas id="profitChart"></canvas>
                    </div>
                </div>
            </div>

            <div class="gantt-section">
                <h3>📅 Gantt Chart Timeline</h3>
                <div class="gantt-container" id="ganttContainer"></div>
            </div>

            <div class="schedule-section">
                <h3>📋 Detailed Schedule</h3>
                <div class="schedule-table">
                    <table id="scheduleTable">
                        <thead><tr><th>Task ID</th><th>Task Name</th><th>Resource</th><th>Start</th><th>End</th><th>Duration</th><th>Deadline</th><th>Status</th><th>Profit</th></tr></thead>
                        <tbody id="scheduleBody"></tbody>
                    </table>
                </div>
            </div>

            <div class="schedule-section" id="missedSection">
                <h3>⚠️ Missed Tasks</h3>
                <div class="schedule-table">
                    <table id="missedTable">
                        <thead><tr><th>Task ID</th><th>Task Name</th><th>Deadline</th><th>Priority</th><th>Profit Lost</th></tr></thead>
                        <tbody id="missedBody"></tbody>
                    </table>
                </div>
            </div>
        </div>

        <div class="loading" id="loadingMessage">Loading dashboard... Click "Run Scheduler" to start</div>
    </div>

    <script>
        let resourceChart, completionChart, cumulativeChart, profitChart;

        async function runScheduler() {
            showLoading();
            hideError();
            
            const tasksFile = document.getElementById('tasksFile').value;
            const resourcesFile = document.getElementById('resourcesFile').value;
            const horizon = parseInt(document.getElementById('horizon').value);

            try {
                const response = await fetch('/schedule', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        tasks_file: tasksFile,
                        resources_file: resourcesFile,
                        horizon: horizon
                    })
                });

                if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
                const data = await response.json();
                displayResults(data);
            } catch (error) {
                showError(`Failed: ${error.message}. Is server running?`);
            }
        }

        function displayResults(data) {
            document.getElementById('totalTasks').innerText = data.kpis.summary.total_tasks;
            document.getElementById('completedTasks').innerText = data.kpis.summary.completed_tasks;
            document.getElementById('onTimeRate').innerHTML = data.kpis.summary.on_time_rate + '<span class="unit">%</span>';
            document.getElementById('profitEarned').innerText = data.kpis.profit.total_earned;
            document.getElementById('profitLost').innerText = data.kpis.profit.total_lost;
            document.getElementById('efficiency').innerHTML = data.kpis.profit.efficiency_percentage + '<span class="unit">%</span>';

            updateResourceChart(data.chart_data.resource_utilization);
            updateCompletionChart(data.chart_data.completion_status);
            updateCumulativeChart(data.chart_data.cumulative_completion);
            updateProfitChart(data.chart_data.profit_breakdown);
            updateGanttChart(data.chart_data.timeline);
            updateScheduleTable(data.scheduled_tasks);
            updateMissedTable(data.missed_tasks);
            
            document.getElementById('chartsSection').style.display = 'block';
            document.getElementById('loadingMessage').style.display = 'none';
        }

        function updateResourceChart(data) {
            const ctx = document.getElementById('resourceChart').getContext('2d');
            if (resourceChart) resourceChart.destroy();
            resourceChart = new Chart(ctx, {
                type: 'pie',
                data: { labels: data.labels, datasets: [{ data: data.values, backgroundColor: ['#667eea', '#764ba2', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'], borderWidth: 2 }] },
                options: { responsive: true, maintainAspectRatio: true, plugins: { legend: { position: 'bottom', labels: { font: { size: 11 } } } } }
            });
        }

        function updateCompletionChart(data) {
            const ctx = document.getElementById('completionChart').getContext('2d');
            if (completionChart) completionChart.destroy();
            completionChart = new Chart(ctx, {
                type: 'doughnut',
                data: { labels: ['On Time', 'Late', 'Missed'], datasets: [{ data: [data.on_time, data.late, data.missed], backgroundColor: ['#10b981', '#f59e0b', '#ef4444'], borderWidth: 2 }] },
                options: { responsive: true, maintainAspectRatio: true, plugins: { legend: { position: 'bottom', labels: { font: { size: 11 } } } } }
            });
        }

        function updateCumulativeChart(data) {
            const ctx = document.getElementById('cumulativeChart').getContext('2d');
            if (cumulativeChart) cumulativeChart.destroy();
            cumulativeChart = new Chart(ctx, {
                type: 'line',
                data: { labels: data.times, datasets: [{ label: 'Completed Tasks', data: data.tasks, borderColor: '#667eea', backgroundColor: 'rgba(102, 126, 234, 0.1)', fill: true, tension: 0.4 }] },
                options: { responsive: true, maintainAspectRatio: true, plugins: { legend: { position: 'bottom' } }, scales: { x: { title: { display: true, text: 'Time (hours)' } }, y: { title: { display: true, text: 'Tasks Completed' } } } }
            });
        }

        function updateProfitChart(data) {
            const ctx = document.getElementById('profitChart').getContext('2d');
            if (profitChart) profitChart.destroy();
            profitChart = new Chart(ctx, {
                type: 'bar',
                data: { labels: ['Earned', 'Lost', 'Potential'], datasets: [{ label: 'Profit', data: [data.earned, data.lost, data.potential], backgroundColor: ['#10b981', '#ef4444', '#667eea'], borderRadius: 8 }] },
                options: { responsive: true, maintainAspectRatio: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, title: { display: true, text: 'Profit' } } } }
            });
        }

        function updateGanttChart(timeline) {
            const container = document.getElementById('ganttContainer');
            container.innerHTML = '';
            const byResource = {};
            for (const task of timeline) { if (!byResource[task.resource]) byResource[task.resource] = []; byResource[task.resource].push(task); }
            const maxTime = Math.max(...timeline.map(t => t.end), 48);
            const timeScale = Math.min(800 / maxTime, 20);
            for (const [resId, tasks] of Object.entries(byResource)) {
                const rowDiv = document.createElement('div'); rowDiv.className = 'gantt-row';
                const label = document.createElement('div'); label.className = 'gantt-label'; label.innerText = `🎯 ${resId}`; rowDiv.appendChild(label);
                const barContainer = document.createElement('div'); barContainer.className = 'gantt-bar-container'; barContainer.style.position = 'relative'; barContainer.style.height = '36px';
                for (const task of tasks.sort((a,b) => a.start - b.start)) {
                    const bar = document.createElement('div'); bar.className = 'gantt-bar' + (task.on_time ? '' : ' late');
                    bar.style.left = (task.start * timeScale) + 'px'; bar.style.width = (task.duration * timeScale) + 'px';
                    bar.innerText = `${task.task_id} (${task.start}-${task.end})`; barContainer.appendChild(bar);
                }
                rowDiv.appendChild(barContainer); container.appendChild(rowDiv);
            }
        }

        function updateScheduleTable(tasks) {
            const tbody = document.getElementById('scheduleBody'); tbody.innerHTML = '';
            for (const task of tasks) {
                const row = tbody.insertRow();
                row.insertCell(0).innerText = task.task_id; row.insertCell(1).innerText = task.task_name;
                row.insertCell(2).innerText = task.resource_id; row.insertCell(3).innerText = task.start_time;
                row.insertCell(4).innerText = task.end_time; row.insertCell(5).innerText = task.duration;
                row.insertCell(6).innerText = task.deadline;
                row.insertCell(7).innerHTML = task.completed_on_time ? '<span class="on-time">✓ On Time</span>' : '<span class="late">⚠ Late</span>';
                row.insertCell(8).innerText = task.profit_earned;
            }
        }

        function updateMissedTable(tasks) {
            const tbody = document.getElementById('missedBody'); tbody.innerHTML = '';
            if (tasks.length === 0) { const row = tbody.insertRow(); const cell = row.insertCell(0); cell.colSpan = 5; cell.innerText = '✨ All tasks completed!'; cell.style.textAlign = 'center'; cell.style.color = '#10b981'; return; }
            for (const task of tasks) { const row = tbody.insertRow();
                row.insertCell(0).innerText = task.task_id; row.insertCell(1).innerText = task.task_name;
                row.insertCell(2).innerText = task.deadline; row.insertCell(3).innerText = task.priority;
                row.insertCell(4).innerText = task.profit_lost;
            }
        }

        function showLoading() { document.getElementById('chartsSection').style.display = 'none'; document.getElementById('loadingMessage').style.display = 'block'; }
        function showError(msg) { const errorDiv = document.getElementById('errorMessage'); errorDiv.innerText = msg; errorDiv.style.display = 'block'; document.getElementById('loadingMessage').style.display = 'none'; setTimeout(() => errorDiv.style.display = 'none', 5000); }
        function hideError() { document.getElementById('errorMessage').style.display = 'none'; }

        setTimeout(() => runScheduler(), 500);
    </script>
</body>
</html>
'''


def run_server():
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    run_server()