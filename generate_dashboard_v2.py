#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成答疑评估可视化仪表盘 V2
基于新评分提示词（满分10分，4档）
"""

import json
import os
from datetime import datetime

RESULT_JSON = r'c:\Users\Administrator\WorkBuddy\20260422103408\兼职答疑AI评估系统\output\evaluation_results_v2.json'
OUTPUT_HTML = r'c:\Users\Administrator\WorkBuddy\20260422103408\兼职答疑AI评估系统\output\dashboard_v2.html'


def load_data():
    with open(RESULT_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_grade_label(score):
    """根据分数返回档位标签"""
    if score == 10:
        return ('优秀', '#52c41a')
    elif score == 8:
        return ('良好', '#1890ff')
    elif score == 6:
        return ('合格', '#faad14')
    else:
        return ('不合格', '#f5222d')


def generate_html(data):
    results = data['评分明细']
    stats = data['统计']
    grade_colors = {'优秀': '#52c41a', '良好': '#1890ff', '合格': '#faad14', '不合格': '#f5222d'}

    # 老师排名数据
    teacher_stats = stats['老师统计']
    teacher_labels = [f"{s['姓名']}（{s['答疑数']}条）" for s in teacher_stats]
    teacher_scores = [s['平均分'] for s in teacher_stats]

    # 档位分布
    grade_distribution = {'优秀': 0, '良好': 0, '合格': 0, '不合格': 0}
    for r in results:
        grade, _ = get_grade_label(r['评分'])
        grade_distribution[grade] += 1

    # 明细表
    detail_rows = ''
    for r in results:
        grade, color = get_grade_label(r['评分'])
        detail_rows += f'''
        <tr>
            <td><strong>{r['姓名']}</strong></td>
            <td>{r['题目ID']}</td>
            <td><span class="tag scene">{r['场景类型']}</span></td>
            <td class="left">{r['还原题目'][:60]}...</td>
            <td style="color:{color};font-weight:bold">{r['评分']}分</td>
            <td><span class="tag grade" style="background:{color}20;color:{color}">{grade}</span></td>
            <td class="left">{r['评分理由'][:80]}</td>
        </tr>'''

    # 档位颜色配置
    grade_colors_js = {
        '优秀': 'rgba(82,196,26,0.8)',
        '良好': 'rgba(24,144,255,0.8)',
        '合格': 'rgba(250,173,20,0.8)',
        '不合格': 'rgba(245,34,45,0.8)',
    }

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>答疑AI评估仪表盘 V2（满分10分）</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, 'Microsoft YaHei', sans-serif;
            background: #f5f6fa;
            color: #333;
            padding: 20px;
        }}
        .header {{
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: white;
            padding: 28px 32px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }}
        .header h1 {{ font-size: 24px; margin-bottom: 8px; }}
        .header p {{ opacity: 0.8; font-size: 13px; }}
        .header .badge {{
            display: inline-block;
            background: rgba(255,255,255,0.2);
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            margin-right: 8px;
        }}

        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .stat-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
            text-align: center;
            border-top: 3px solid #1a1a2e;
        }}
        .stat-card .num {{
            font-size: 32px;
            font-weight: bold;
            margin: 8px 0;
        }}
        .stat-card .label {{ color: #888; font-size: 13px; }}
        .stat-card .sub {{ color: #aaa; font-size: 11px; margin-top: 4px; }}

        .chart-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 24px;
        }}
        @media (max-width: 900px) {{
            .chart-grid {{ grid-template-columns: 1fr; }}
        }}
        .chart-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        }}
        .chart-card h3 {{ margin-bottom: 16px; color: #333; font-size: 15px; font-weight: 600; }}

        .table-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
            margin-bottom: 24px;
            overflow-x: auto;
        }}
        .table-card h3 {{ margin-bottom: 16px; color: #333; font-size: 15px; font-weight: 600; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
        th {{
            background: #f8f9fa;
            padding: 10px 8px;
            text-align: left;
            font-weight: 600;
            border-bottom: 2px solid #dee2e6;
            white-space: nowrap;
        }}
        td {{ padding: 10px 8px; border-bottom: 1px solid #f0f0f0; }}
        td.left {{ text-align: left; }}
        tr:hover {{ background: #fafafa; }}
        tr:last-child td {{ border-bottom: none; }}

        .tag {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 500;
        }}
        .tag.scene {{ background: #f0f1ff; color: #555; }}
        .tag.grade {{ padding: 3px 10px; border-radius: 12px; }}

        .footer {{
            text-align: center;
            color: #999;
            font-size: 12px;
            padding: 20px;
        }}

        .grade-legend {{
            display: flex;
            gap: 16px;
            margin-top: 12px;
            flex-wrap: wrap;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 12px;
            color: #666;
        }}
        .legend-dot {{
            width: 10px;
            height: 10px;
            border-radius: 50%;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🎯 答疑AI评估仪表盘 V2</h1>
        <p>
            <span class="badge">满分10分制</span>
            <span class="badge">4档评分</span>
            评估时间: {data.get('评估时间', 'N/A')}
        </p>
    </div>

    <div class="stats-grid">
        <div class="stat-card">
            <div class="label">总答疑数</div>
            <div class="num" style="color:#1a1a2e">{stats['总体']['总答疑数']}</div>
        </div>
        <div class="stat-card">
            <div class="label">参与老师</div>
            <div class="num" style="color:#1a1a2e">{stats['总体']['参与老师数']}</div>
        </div>
        <div class="stat-card">
            <div class="label">平均分</div>
            <div class="num" style="color:#faad14">{stats['总体']['平均分']}</div>
            <div class="sub">满分10分</div>
        </div>
        <div class="stat-card">
            <div class="label">优秀率</div>
            <div class="num" style="color:#52c41a">{stats['总体']['优秀率']}</div>
        </div>
        <div class="stat-card">
            <div class="label">合格率</div>
            <div class="num" style="color:#1890ff">{stats['总体']['合格率']}</div>
        </div>
        <div class="stat-card">
            <div class="label">优秀(10分)</div>
            <div class="num" style="color:#52c41a">{grade_distribution['优秀']}</div>
        </div>
        <div class="stat-card">
            <div class="label">良好(8分)</div>
            <div class="num" style="color:#1890ff">{grade_distribution['良好']}</div>
        </div>
        <div class="stat-card">
            <div class="label">合格(6分)</div>
            <div class="num" style="color:#faad14">{grade_distribution['合格']}</div>
        </div>
        <div class="stat-card">
            <div class="label">不合格(0分)</div>
            <div class="num" style="color:#f5222d">{grade_distribution['不合格']}</div>
        </div>
    </div>

    <div class="chart-grid">
        <div class="chart-card">
            <h3>📊 老师均分排名（满分10分）</h3>
            <canvas id="rankChart"></canvas>
        </div>
        <div class="chart-card">
            <h3>🥧 档位分布</h3>
            <canvas id="pieChart"></canvas>
            <div class="grade-legend">
                <div class="legend-item"><div class="legend-dot" style="background:#52c41a"></div>优秀(10分)</div>
                <div class="legend-item"><div class="legend-dot" style="background:#1890ff"></div>良好(8分)</div>
                <div class="legend-item"><div class="legend-dot" style="background:#faad14"></div>合格(6分)</div>
                <div class="legend-item"><div class="legend-dot" style="background:#f5222d"></div>不合格(0分)</div>
            </div>
        </div>
    </div>

    <div class="table-card">
        <h3>📋 评分明细</h3>
        <table>
            <thead>
                <tr>
                    <th>老师</th>
                    <th>题目ID</th>
                    <th>场景</th>
                    <th>题目摘要</th>
                    <th>分数</th>
                    <th>档位</th>
                    <th>评分理由</th>
                </tr>
            </thead>
            <tbody>
                {detail_rows}
            </tbody>
        </table>
    </div>

    <div class="footer">
        <p>答疑AI评估系统 V2 | {data.get('评分规则', '')} | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>

    <script>
        // 老师排名
        new Chart(document.getElementById('rankChart'), {{
            type: 'bar',
            data: {{
                labels: {json.dumps(teacher_labels, ensure_ascii=False)},
                datasets: [{{
                    label: '均分',
                    data: {json.dumps(teacher_scores)},
                    backgroundColor: ['#1a1a2e', '#16213e', '#0f3460', '#533483'],
                    borderRadius: 6,
                    barThickness: 40,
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
                    x: {{ max: 10, title: {{ display: true, text: '平均分（满分10分）' }}, grid: {{ color: '#f0f0f0' }} }},
                    y: {{ grid: {{ display: false }} }}
                }}
            }}
        }});

        // 档位分布饼图
        new Chart(document.getElementById('pieChart'), {{
            type: 'doughnut',
            data: {{
                labels: ['优秀(10分)', '良好(8分)', '合格(6分)', '不合格(0分)'],
                datasets: [{{
                    data: [
                        {grade_distribution['优秀']},
                        {grade_distribution['良好']},
                        {grade_distribution['合格']},
                        {grade_distribution['不合格']},
                    ],
                    backgroundColor: ['#52c41a', '#1890ff', '#faad14', '#f5222d'],
                    borderWidth: 0,
                }}]
            }},
            options: {{
                responsive: true,
                cutout: '60%',
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        callbacks: {{
                            label: ctx => ` ${{ctx.label}}: ${{ctx.parsed}}条`
                        }}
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
    print('生成 V2 版可视化仪表盘')
    print('='*60)

    data = load_data()
    html = generate_html(data)

    os.makedirs(os.path.dirname(OUTPUT_HTML), exist_ok=True)
    with open(OUTPUT_HTML, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f'✅ 仪表盘已生成: {OUTPUT_HTML}')


if __name__ == '__main__':
    main()
