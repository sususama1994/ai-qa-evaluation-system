#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成答疑评估可视化仪表盘
从 evaluation_results_new.json 读取数据，生成 HTML 仪表盘
"""

import json
import os
from datetime import datetime

RESULT_JSON = r'c:\Users\Administrator\WorkBuddy\20260422103408\兼职答疑AI评估系统\output\evaluation_results_new.json'
OUTPUT_HTML = r'c:\Users\Administrator\WorkBuddy\20260422103408\兼职答疑AI评估系统\output\dashboard_new.html'


def load_data():
    with open(RESULT_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def generate_teacher_chart_data(results):
    """生成老师排名图表数据"""
    teacher_stats = {}
    for r in results:
        name = r['姓名']
        if name not in teacher_stats:
            teacher_stats[name] = {'scores': [], 'count': 0}
        teacher_stats[name]['scores'].append(r['总分'])
        teacher_stats[name]['count'] += 1

    # 计算平均分并排序
    sorted_teachers = sorted(
        teacher_stats.items(),
        key=lambda x: sum(x[1]['scores']) / x[1]['count'],
        reverse=True
    )

    labels = [f'{name} ({stat["count"]}条)' for name, stat in sorted_teachers]
    scores = [round(sum(s['scores']) / s['count'], 1) for _, s in sorted_teachers]

    return labels, scores


def generate_dimension_chart_data(results):
    """生成维度分析数据"""
    dimensions = ['准确性', '专业表达', '扩展内容', '完整性']
    teacher_stats = {}

    for r in results:
        name = r['姓名']
        if name not in teacher_stats:
            teacher_stats[name] = {d: [] for d in dimensions}
        for d in dimensions:
            teacher_stats[name][d].append(r['评分'][d]['score'])

    # 计算各老师各维度平均分
    teachers = list(teacher_stats.keys())
    dimension_averages = {}
    for d in dimensions:
        dimension_averages[d] = [
            round(sum(teacher_stats[t][d]) / len(teacher_stats[t][d]), 1)
            for t in teachers
        ]

    return teachers, dimensions, dimension_averages


def generate_html(data):
    """生成HTML仪表盘"""
    results = data['结果']
    stats = data['统计']

    # 老师排名数据
    teacher_labels, teacher_scores = generate_teacher_chart_data(results)

    # 维度分析数据
    teachers, dimensions, dimension_averages = generate_dimension_chart_data(results)

    # 评分明细
    detail_rows = ''
    for r in results:
        scores = r['评分']
        detail_rows += f'''
        <tr>
            <td>{r['姓名']}</td>
            <td>{r['题目ID']}</td>
            <td class="left">{r['问题摘要'][:50]}...</td>
            <td class="{'high' if scores['准确性']['score']>=30 else 'medium' if scores['准确性']['score']>=20 else 'low'}">{scores['准确性']['score']}</td>
            <td class="{'high' if scores['专业表达']['score']>=20 else 'medium' if scores['专业表达']['score']>=15 else 'low'}">{scores['专业表达']['score']}</td>
            <td class="{'high' if scores['扩展内容']['score']>=15 else 'medium' if scores['扩展内容']['score']>=10 else 'low'}">{scores['扩展内容']['score']}</td>
            <td class="{'high' if scores['完整性']['score']>=16 else 'medium' if scores['完整性']['score']>=12 else 'low'}">{scores['完整性']['score']}</td>
            <td class="{'high' if r['总分']>=80 else 'medium' if r['总分']>=60 else 'low'}"><strong>{r['总分']}</strong></td>
        </tr>'''

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>兼职答疑AI评估仪表盘</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, 'Microsoft YaHei', sans-serif;
            background: #f0f2f5;
            color: #333;
            padding: 20px;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }}
        .header h1 {{ font-size: 28px; margin-bottom: 8px; }}
        .header p {{ opacity: 0.9; font-size: 14px; }}

        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .stat-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
            text-align: center;
        }}
        .stat-card .num {{
            font-size: 36px;
            font-weight: bold;
            color: #667eea;
            margin: 8px 0;
        }}
        .stat-card .label {{ color: #888; font-size: 14px; }}

        .chart-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 24px;
        }}
        .chart-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        }}
        .chart-card h3 {{
            margin-bottom: 16px;
            color: #333;
            font-size: 16px;
        }}

        .table-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
            margin-bottom: 24px;
            overflow-x: auto;
        }}
        .table-card h3 {{
            margin-bottom: 16px;
            color: #333;
            font-size: 16px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 14px;
        }}
        th {{
            background: #f8f9fa;
            padding: 12px 8px;
            text-align: left;
            font-weight: 600;
            border-bottom: 2px solid #dee2e6;
        }}
        td {{
            padding: 10px 8px;
            border-bottom: 1px solid #eee;
        }}
        td.left {{ text-align: left; }}
        tr:hover {{ background: #f8f9fa; }}

        .high {{ color: #52c41a; font-weight: bold; }}
        .medium {{ color: #faad14; font-weight: bold; }}
        .low {{ color: #f5222d; font-weight: bold; }}

        .footer {{
            text-align: center;
            color: #999;
            font-size: 12px;
            padding: 20px;
        }}

        @media (max-width: 768px) {{
            .chart-grid {{ grid-template-columns: 1fr; }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🎯 兼职答疑AI评估仪表盘</h1>
        <p>评估时间: {data.get('评估时间', 'N/A')} | 数据来源: 答疑AI分析-工单筛选数据.xlsx</p>
    </div>

    <div class="stats-grid">
        <div class="stat-card">
            <div class="label">总答疑数</div>
            <div class="num">{stats['总答疑数']}</div>
        </div>
        <div class="stat-card">
            <div class="label">参与老师</div>
            <div class="num">{stats['参与老师数']}</div>
        </div>
        <div class="stat-card">
            <div class="label">平均分</div>
            <div class="num">{stats['平均分']}</div>
        </div>
        <div class="stat-card">
            <div class="label">评估维度</div>
            <div class="num">4</div>
            <div class="label">准确性35 | 表达25 | 扩展20 | 完整20</div>
        </div>
    </div>

    <div class="chart-grid">
        <div class="chart-card">
            <h3>📊 老师均分排名</h3>
            <canvas id="rankChart"></canvas>
        </div>
        <div class="chart-card">
            <h3>📈 各维度均分对比</h3>
            <canvas id="dimensionChart"></canvas>
        </div>
    </div>

    <div class="table-card">
        <h3>📋 评分明细表</h3>
        <table>
            <thead>
                <tr>
                    <th>老师</th>
                    <th>题目ID</th>
                    <th>问题摘要</th>
                    <th>准确性(35)</th>
                    <th>表达(25)</th>
                    <th>扩展(20)</th>
                    <th>完整(20)</th>
                    <th>总分</th>
                </tr>
            </thead>
            <tbody>
                {detail_rows}
            </tbody>
        </table>
    </div>

    <div class="footer">
        <p>由 兼职答疑AI评估系统 自动生成 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>

    <script>
        // 老师排名图表
        new Chart(document.getElementById('rankChart'), {{
            type: 'bar',
            data: {{
                labels: {json.dumps(teacher_labels, ensure_ascii=False)},
                datasets: [{{
                    label: '均分',
                    data: {json.dumps(teacher_scores)},
                    backgroundColor: ['#667eea', '#764ba2', '#f093fb', '#4facfe'],
                    borderRadius: 6,
                }}]
            }},
            options: {{
                indexAxis: 'y',
                responsive: true,
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        callbacks: {{
                            label: ctx => `均分: ${{ctx.parsed.x}}`
                        }}
                    }}
                }},
                scales: {{
                    x: {{
                        max: 100,
                        title: {{ display: true, text: '平均分' }}
                    }}
                }}
            }}
        }});

        // 维度对比图表
        new Chart(document.getElementById('dimensionChart'), {{
            type: 'radar',
            data: {{
                labels: {json.dumps(dimensions, ensure_ascii=False)},
                datasets: [
                    {{
                        label: '{teachers[0] if teachers else ""}',
                        data: {json.dumps([dimension_averages[d][0] for d in dimensions] if teachers else [0,0,0,0])},
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102,126,234,0.1)',
                    }}{''.join([f'''
                    ,{{
                        label: '{teachers[i] if i < len(teachers) else ""}',
                        data: {json.dumps([dimension_averages[d][i] for d in dimensions])},
                        borderColor: {json.dumps(['#764ba2', '#f093fb', '#4facfe', '#43e97b'][i % 5])},
                        backgroundColor: 'rgba(0,0,0,0)',
                    }}''' for i in range(1, len(teachers))])}
                ]
            }},
            options: {{
                responsive: true,
                scales: {{
                    r: {{
                        max: 35,
                        min: 0,
                        ticks: {{ stepSize: 5 }}
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>'''

    return html


def main():
    print('='*60)
    print('生成可视化仪表盘')
    print('='*60)

    # 加载数据
    data = load_data()
    print(f'加载评估结果: {len(data["结果"])} 条记录')

    # 生成HTML
    html = generate_html(data)

    # 保存
    os.makedirs(os.path.dirname(OUTPUT_HTML), exist_ok=True)
    with open(OUTPUT_HTML, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f'✅ 仪表盘已生成: {OUTPUT_HTML}')
    print(f'   请在浏览器中打开查看')


if __name__ == '__main__':
    main()
