#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成综合评估Web页面
基于evaluation_results.json数据创建可视化仪表盘
"""

import json
import os
from datetime import datetime

RESULT_JSON = 'output/evaluation_results.json'
OUTPUT_HTML = 'output/comprehensive_dashboard.html'


def load_data():
    """加载评估结果数据"""
    with open(RESULT_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def calculate_stats(results):
    """计算统计数据"""
    if not results:
        return {}
    
    total_records = len(results)
    total_score = sum(r['total_score'] for r in results)
    avg_score = total_score / total_records if total_records > 0 else 0
    
    # 按科目统计
    subject_stats = {}
    for r in results:
        subject = r.get('subject', 'general')
        if subject not in subject_stats:
            subject_stats[subject] = {'count': 0, 'total_score': 0}
        subject_stats[subject]['count'] += 1
        subject_stats[subject]['total_score'] += r['total_score']
    
    # 按老师统计
    teacher_stats = {}
    for r in results:
        teacher = r.get('staff_name', 'unknown')
        if teacher not in teacher_stats:
            teacher_stats[teacher] = {
                'count': 0,
                'total_score': 0,
                'timeliness_total': 0,
                'accuracy_total': 0,
                'professionalism_total': 0,
                'extension_total': 0,
                'response_time_total': 0
            }
        teacher_stats[teacher]['count'] += 1
        teacher_stats[teacher]['total_score'] += r['total_score']
        teacher_stats[teacher]['timeliness_total'] += r.get('timeliness_score', 0)
        teacher_stats[teacher]['accuracy_total'] += r.get('accuracy_score', 0)
        teacher_stats[teacher]['professionalism_total'] += r.get('professionalism_score', 0)
        teacher_stats[teacher]['extension_total'] += r.get('extension_score', 0)
        teacher_stats[teacher]['response_time_total'] += r.get('response_minutes', 0)
    
    # 计算平均值
    for teacher, stats in teacher_stats.items():
        cnt = stats['count']
        stats['avg_score'] = stats['total_score'] / cnt
        stats['avg_timeliness'] = stats['timeliness_total'] / cnt
        stats['avg_accuracy'] = stats['accuracy_total'] / cnt
        stats['avg_professionalism'] = stats['professionalism_total'] / cnt
        stats['avg_extension'] = stats['extension_total'] / cnt
        stats['avg_response_time'] = stats['response_time_total'] / cnt
    
    # 计算及时回复率（假设60分钟内为及时）
    timely_count = sum(1 for r in results if r.get('response_minutes', 0) <= 60)
    timely_rate = (timely_count / total_records) * 100 if total_records > 0 else 0
    
    return {
        'total_records': total_records,
        'avg_score': avg_score,
        'avg_response_time': sum(r.get('response_minutes', 0) for r in results) / total_records if total_records > 0 else 0,
        'timely_rate': timely_rate,
        'teacher_count': len(teacher_stats),
        'subject_stats': subject_stats,
        'teacher_stats': teacher_stats
    }


def get_grade_label(score):
    """根据分数返回等级标签"""
    if score >= 90:
        return ('优秀', '#52c41a', 'grade-excellent')
    elif score >= 80:
        return ('良好', '#1890ff', 'grade-good')
    elif score >= 60:
        return ('合格', '#faad14', 'grade-pass')
    else:
        return ('不合格', '#f5222d', 'grade-fail')


def generate_html(results, stats):
    """生成HTML页面"""
    subject_names = {
        'nursing': '护理学',
        'clinical': '临床医学',
        'pharmacology': '药理学',
        'anatomy': '解剖学',
        'physiology': '生理学',
        'general': '综合'
    }
    
    grade, grade_color, grade_class = get_grade_label(stats['avg_score'])
    
    # 老师排名数据
    teacher_list = sorted(stats['teacher_stats'].items(), key=lambda x: x[1]['avg_score'], reverse=True)
    teacher_names = [t[0] for t in teacher_list]
    teacher_scores = [round(t[1]['avg_score'], 1) for t in teacher_list]
    
    # 科目分布
    subject_names_list = [subject_names.get(s, s) for s in stats['subject_stats'].keys()]
    subject_counts = [stats['subject_stats'][s]['count'] for s in stats['subject_stats'].keys()]
    
    # 维度数据（雷达图）
    dim_labels = ['及时性', '准确性', '专业表达', '扩展内容']
    if teacher_list:
        top_teacher = teacher_list[0][1]
        dim_data = [
            top_teacher['avg_timeliness'],
            top_teacher['avg_accuracy'],
            top_teacher['avg_professionalism'],
            top_teacher['avg_extension']
        ]
    else:
        dim_data = [0, 0, 0, 0]
    
    # 评估明细表格
    detail_rows = ''
    for i, r in enumerate(results, 1):
        r_grade, r_color, r_class = get_grade_label(r['total_score'])
        subject = subject_names.get(r.get('subject', 'general'), r.get('subject', 'general'))
        detail_rows += f'''
        <tr>
            <td>{i}</td>
            <td>{r.get('staff_name', 'unknown')}</td>
            <td>{subject}</td>
            <td>{r.get('response_minutes', 0)}分钟</td>
            <td>{r.get('timeliness_score', 0)}</td>
            <td>{r.get('accuracy_score', 0)}</td>
            <td>{r.get('professionalism_score', 0)}</td>
            <td>{r.get('extension_score', 0)}</td>
            <td><span class="score-value" style="color:{r_color}">{round(r['total_score'], 1)}</span></td>
            <td><span class="grade-badge {r_class}">{r_grade}</span></td>
        </tr>'''
    
    # 老师排名表格
    teacher_rows = ''
    for i, (teacher, t_stats) in enumerate(teacher_list, 1):
        t_grade, t_color, t_class = get_grade_label(t_stats['avg_score'])
        rank_class = 'rank-1' if i == 1 else 'rank-2' if i == 2 else 'rank-3' if i == 3 else 'rank-default'
        teacher_rows += f'''
        <tr>
            <td><span class="rank-badge {rank_class}">{i}</span></td>
            <td><strong>{teacher}</strong></td>
            <td>{t_stats['count']}条</td>
            <td><span class="mini-bar"><span style="width:{t_stats['avg_score']}%"></span></span>{round(t_stats['avg_score'], 1)}</td>
            <td>{round(t_stats['avg_response_time'], 1)}分钟</td>
            <td>{round(t_stats['avg_timeliness'], 0)}%</td>
            <td><span class="grade-badge {t_class}">{t_grade}</span></td>
        </tr>'''
    
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>综合评估仪表盘 - 兼职答疑AI评估系统</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Microsoft YaHei', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{ max-width: 1500px; margin: 0 auto; }}
        
        header {{
            text-align: center;
            color: white;
            padding: 30px 0;
            margin-bottom: 30px;
        }}
        header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
        }}
        header p {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        
        .stats-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .stat-card {{
            background: white;
            border-radius: 16px;
            padding: 25px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.15);
            transition: transform 0.3s;
        }}
        .stat-card:hover {{ transform: translateY(-5px); }}
        .stat-icon {{
            width: 50px;
            height: 50px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5em;
            margin-bottom: 15px;
        }}
        .stat-icon.blue {{ background: #e3f2fd; color: #1976d2; }}
        .stat-icon.green {{ background: #e8f5e9; color: #388e3c; }}
        .stat-icon.orange {{ background: #fff3e0; color: #f57c00; }}
        .stat-icon.purple {{ background: #f3e5f5; color: #7b1fa2; }}
        .stat-icon.red {{ background: #ffebee; color: #c62828; }}
        .stat-icon.cyan {{ background: #e0f7fa; color: #00838f; }}
        .stat-card h3 {{ color: #666; font-size: 0.9em; margin-bottom: 8px; }}
        .stat-card .value {{ font-size: 2.2em; font-weight: bold; color: #333; }}
        .stat-card .sub {{ color: #888; font-size: 0.85em; margin-top: 5px; }}
        .stat-card .grade-badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 600;
            margin-top: 10px;
        }}
        
        .charts-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }}
        @media (max-width: 1200px) {{
            .charts-grid {{ grid-template-columns: repeat(2, 1fr); }}
        }}
        @media (max-width: 768px) {{
            .charts-grid {{ grid-template-columns: 1fr; }}
        }}
        
        .chart-card {{
            background: white;
            border-radius: 16px;
            padding: 25px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.15);
        }}
        .chart-card h3 {{
            color: #333;
            font-size: 1.2em;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #f0f0f0;
        }}
        
        .full-width {{
            grid-column: 1 / -1;
        }}
        
        .table-card {{
            background: white;
            border-radius: 16px;
            padding: 25px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.15);
            margin-bottom: 30px;
            overflow-x: auto;
        }}
        .table-card h3 {{
            color: #333;
            font-size: 1.2em;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #f0f0f0;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 14px;
        }}
        th {{
            background: #f8f9fa;
            padding: 12px 15px;
            text-align: left;
            font-weight: 600;
            color: #666;
            border-bottom: 2px solid #e0e0e0;
            white-space: nowrap;
        }}
        td {{
            padding: 12px 15px;
            border-bottom: 1px solid #f0f0f0;
        }}
        tr:hover {{ background: #fafafa; }}
        
        .rank-badge {{
            display: inline-block;
            width: 30px;
            height: 30px;
            border-radius: 50%;
            text-align: center;
            line-height: 30px;
            font-weight: bold;
            color: white;
        }}
        .rank-1 {{ background: linear-gradient(135deg, #ffd700, #ffb700); }}
        .rank-2 {{ background: linear-gradient(135deg, #c0c0c0, #a8a8a8); }}
        .rank-3 {{ background: linear-gradient(135deg, #cd7f32, #b5651d); }}
        .rank-default {{ background: #e0e0e0; color: #666; }}
        
        .grade-badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 600;
        }}
        .grade-excellent {{ background: #00BFFF; color: white; }}
        .grade-good {{ background: #00CED1; color: white; }}
        .grade-pass {{ background: #FFD700; color: #333; }}
        .grade-fail {{ background: #FF8C00; color: white; }}
        
        .mini-bar {{
            width: 80px;
            height: 8px;
            background: #e0e0e0;
            border-radius: 4px;
            display: inline-block;
            vertical-align: middle;
            margin-right: 10px;
            overflow: hidden;
        }}
        .mini-bar span {{
            display: block;
            height: 100%;
            background: linear-gradient(90deg, #667eea, #764ba2);
            border-radius: 4px;
        }}
        
        .score-value {{
            font-weight: bold;
            font-size: 1.1em;
        }}
        
        footer {{
            text-align: center;
            color: rgba(255,255,255,0.7);
            padding: 20px;
            font-size: 0.9em;
        }}
        
        .section-divider {{
            height: 2px;
            background: rgba(255,255,255,0.2);
            margin: 30px 0;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📊 兼职答疑综合评估仪表盘</h1>
            <p>评估周期：{datetime.now().strftime('%Y年%m月')} | 报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </header>
        
        <div class="stats-cards">
            <div class="stat-card">
                <div class="stat-icon blue">📝</div>
                <h3>评估答疑总数</h3>
                <div class="value">{stats['total_records']}</div>
                <div class="sub">条回复记录</div>
            </div>
            <div class="stat-card">
                <div class="stat-icon green">👥</div>
                <h3>兼职员工数</h3>
                <div class="value">{stats['teacher_count']}</div>
                <div class="sub">位员工参与答疑</div>
            </div>
            <div class="stat-card">
                <div class="stat-icon orange">⏱️</div>
                <h3>平均响应时长</h3>
                <div class="value">{round(stats['avg_response_time'], 1)}</div>
                <div class="sub">分钟</div>
            </div>
            <div class="stat-card">
                <div class="stat-icon purple">⭐</div>
                <h3>全员平均分</h3>
                <div class="value" style="color:{grade_color}">{round(stats['avg_score'], 1)}</div>
                <div class="sub">综合评分</div>
                <span class="grade-badge {grade_class}">{grade}</span>
            </div>
            <div class="stat-card">
                <div class="stat-icon cyan">✅</div>
                <h3>及时回复率</h3>
                <div class="value">{round(stats['timely_rate'], 1)}%</div>
                <div class="sub">60分钟内回复</div>
            </div>
        </div>
        
        <div class="charts-grid">
            <div class="chart-card">
                <h3>📈 员工绩效排名</h3>
                <canvas id="barChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>📊 科目分布</h3>
                <canvas id="pieChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>🎯 核心维度分析</h3>
                <canvas id="radarChart"></canvas>
            </div>
        </div>
        
        <div class="table-card">
            <h3>🏆 员工绩效排名详情</h3>
            <table>
                <thead>
                    <tr>
                        <th>排名</th>
                        <th>员工姓名</th>
                        <th>回复数</th>
                        <th>综合得分</th>
                        <th>平均响应时长</th>
                        <th>及时率</th>
                        <th>等级</th>
                    </tr>
                </thead>
                <tbody>
                    {teacher_rows}
                </tbody>
            </table>
        </div>
        
        <div class="table-card">
            <h3>📋 评估明细</h3>
            <table>
                <thead>
                    <tr>
                        <th>序号</th>
                        <th>员工姓名</th>
                        <th>所属科目</th>
                        <th>响应时长</th>
                        <th>及时性</th>
                        <th>准确性</th>
                        <th>专业表达</th>
                        <th>扩展内容</th>
                        <th>综合得分</th>
                        <th>等级</th>
                    </tr>
                </thead>
                <tbody>
                    {detail_rows}
                </tbody>
            </table>
        </div>
        
        <div class="section-divider"></div>
        
        <div class="chart-card full-width">
            <h3>📊 评估维度说明</h3>
            <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; padding: 20px;">
                <div style="background: #e3f2fd; padding: 15px; border-radius: 10px;">
                    <div style="font-size: 1.5em; margin-bottom: 10px;">⏱️</div>
                    <div style="font-weight: bold; color: #1976d2;">及时性 (20%)</div>
                    <div style="color: #666; font-size: 0.9em; margin-top: 5px;">回复响应速度，考核快速响应能力</div>
                </div>
                <div style="background: #e8f5e9; padding: 15px; border-radius: 10px;">
                    <div style="font-size: 1.5em; margin-bottom: 10px;">✅</div>
                    <div style="font-weight: bold; color: #388e3c;">准确性 (35%)</div>
                    <div style="color: #666; font-size: 0.9em; margin-top: 5px;">答案正确无误，考核专业知识掌握</div>
                </div>
                <div style="background: #fff3e0; padding: 15px; border-radius: 10px;">
                    <div style="font-size: 1.5em; margin-bottom: 10px;">📝</div>
                    <div style="font-weight: bold; color: #f57c00;">专业表达 (25%)</div>
                    <div style="color: #666; font-size: 0.9em; margin-top: 5px;">条理清晰、用词规范</div>
                </div>
                <div style="background: #f3e5f5; padding: 15px; border-radius: 10px;">
                    <div style="font-size: 1.5em; margin-bottom: 10px;">📚</div>
                    <div style="font-weight: bold; color: #7b1fa2;">扩展内容 (20%)</div>
                    <div style="color: #666; font-size: 0.9em; margin-top: 5px;">关联考点、提供技巧</div>
                </div>
            </div>
        </div>
        
        <footer>
            <p>兼职答疑AI评估系统 · 本报告仅供内部绩效评估使用</p>
        </footer>
    </div>
    
    <script>
        // 员工绩效排名柱状图
        new Chart(document.getElementById('barChart'), {{
            type: 'bar',
            data: {{
                labels: {json.dumps(teacher_names, ensure_ascii=False)},
                datasets: [{{
                    label: '综合得分',
                    data: {json.dumps(teacher_scores)},
                    backgroundColor: [
                        'rgba(102, 126, 234, 0.8)',
                        'rgba(118, 75, 162, 0.8)',
                        'rgba(255, 99, 132, 0.8)',
                        'rgba(255, 159, 64, 0.8)',
                        'rgba(75, 192, 192, 0.8)'
                    ],
                    borderRadius: 8,
                    barThickness: 40
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        callbacks: {{
                            label: ctx => `得分: ${{ctx.parsed.y}}分`
                        }}
                    }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: true,
                        max: 100,
                        title: {{ display: true, text: '综合得分' }}
                    }}
                }}
            }}
        }});
        
        // 科目分布饼图
        new Chart(document.getElementById('pieChart'), {{
            type: 'doughnut',
            data: {{
                labels: {json.dumps(subject_names_list, ensure_ascii=False)},
                datasets: [{{
                    data: {json.dumps(subject_counts)},
                    backgroundColor: [
                        '#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe', '#00f2fe'
                    ],
                    borderWidth: 0
                }}]
            }},
            options: {{
                responsive: true,
                cutout: '60%',
                plugins: {{
                    legend: {{ position: 'bottom' }}
                }}
            }}
        }});
        
        // 核心维度雷达图
        new Chart(document.getElementById('radarChart'), {{
            type: 'radar',
            data: {{
                labels: {json.dumps(dim_labels, ensure_ascii=False)},
                datasets: [{{
                    label: '平均得分',
                    data: {json.dumps(dim_data)},
                    backgroundColor: 'rgba(102, 126, 234, 0.2)',
                    borderColor: '#667eea',
                    borderWidth: 2,
                    pointBackgroundColor: '#667eea',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: '#667eea'
                }}]
            }},
            options: {{
                responsive: true,
                scales: {{
                    r: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{ stepSize: 20 }}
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
    print('生成综合评估Web页面')
    print('='*60)
    
    # 加载数据
    results = load_data()
    
    # 计算统计数据
    stats = calculate_stats(results)
    
    # 生成HTML
    html = generate_html(results, stats)
    
    # 保存文件
    os.makedirs(os.path.dirname(OUTPUT_HTML), exist_ok=True)
    with open(OUTPUT_HTML, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f'[OK] 综合评估仪表盘已生成: {OUTPUT_HTML}')
    print(f'评估记录数: {stats["total_records"]}')
    print(f'员工数: {stats["teacher_count"]}')
    print(f'平均分: {round(stats["avg_score"], 1)}')


if __name__ == '__main__':
    main()
