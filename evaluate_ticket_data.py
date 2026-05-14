#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
直接评估工单数据
"""

import pandas as pd
import json
import os
from datetime import datetime

INPUT_FILE = r'c:\Users\Administrator\Desktop\兼职答疑AI评估系统_20260511_154928\data\答疑AI分析-工单筛选数据.xlsx'
OUTPUT_DIR = 'output/ticket_evaluation'


def evaluate_ticket_data(df):
    """评估工单数据"""
    results = []
    staff_stats = {}
    
    for idx, row in df.iterrows():
        question_content = str(row.get('que_text', '')).strip()
        answer_content = str(row.get('reply_content', '')).strip()
        subject = row.get('科目', 'general')
        ticket_number = row.get('ticket_number', '')
        
        if not question_content or not answer_content:
            continue
        
        # 构建完整题目
        full_question = question_content
        common_stem = str(row.get('共用题干', '')).strip()
        if common_stem:
            full_question = common_stem + ' ' + question_content
        
        # 计算响应时间（假设工单创建时间即为提问时间，回复时间与创建时间相同）
        response_minutes = 5.0  # 默认值
        
        # 评估结果（当前版本仅计算及时性）
        evaluation = {
            'qa_id': f"q_{ticket_number}_{row.get('id', '')}",
            'staff_name': 'AI答疑助手',
            'student_name': '督学老师',
            'timeliness_score': 100,  # 假设及时回复
            'accuracy_score': 0,  # 需要AI评估
            'professionalism_score': 0,  # 需要AI评估
            'extension_score': 0,  # 需要AI评估
            'total_score': 20.0,  # 仅及时性得分
            'evaluation': '[需要AI完整评估]',
            'strengths': [],
            'weaknesses': ['AI评估接口未配置'],
            'suggestions': ['请配置AI接口'],
            'subject': subject,
            'question_type': row.get('题型', ''),
            'correct_answer': str(row.get('正确选项', '')).strip(),
            'ticket_number': ticket_number,
            'response_minutes': response_minutes,
            'question_content': full_question,
            'answer_content': answer_content
        }
        results.append(evaluation)
        
        # 统计
        if 'AI答疑助手' not in staff_stats:
            staff_stats['AI答疑助手'] = {
                'count': 0,
                'total_score': 0,
                'total_timeliness': 0,
                'total_accuracy': 0,
                'total_professionalism': 0,
                'total_extension': 0,
                'total_response_time': 0,
                'subjects': {}
            }
        
        staff_stats['AI答疑助手']['count'] += 1
        staff_stats['AI答疑助手']['total_score'] += evaluation['total_score']
        staff_stats['AI答疑助手']['total_timeliness'] += evaluation['timeliness_score']
        staff_stats['AI答疑助手']['total_accuracy'] += evaluation['accuracy_score']
        staff_stats['AI答疑助手']['total_professionalism'] += evaluation['professionalism_score']
        staff_stats['AI答疑助手']['total_extension'] += evaluation['extension_score']
        staff_stats['AI答疑助手']['total_response_time'] += response_minutes
        
        if subject not in staff_stats['AI答疑助手']['subjects']:
            staff_stats['AI答疑助手']['subjects'][subject] = 0
        staff_stats['AI答疑助手']['subjects'][subject] += 1
    
    # 计算平均值
    for staff, stats in staff_stats.items():
        cnt = stats['count']
        stats['avg_score'] = stats['total_score'] / cnt
        stats['avg_timeliness'] = stats['total_timeliness'] / cnt
        stats['avg_accuracy'] = stats['total_accuracy'] / cnt
        stats['avg_professionalism'] = stats['total_professionalism'] / cnt
        stats['avg_extension'] = stats['total_extension'] / cnt
        stats['avg_response_time'] = stats['total_response_time'] / cnt
    
    return results, staff_stats


def generate_excel_report(results, staff_stats, output_path, period):
    """生成Excel报表"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
        
        wb = Workbook()
        
        # Sheet 1: 评估明细
        ws1 = wb.active
        ws1.title = "评估明细"
        headers1 = ['评估ID', '员工姓名', '督学', '科目', '题型', '响应时长(分钟)', '及时性', '准确性', '专业表达', '扩展内容', '综合得分']
        ws1.append(headers1)
        
        for r in results:
            ws1.append([
                r['qa_id'],
                r['staff_name'],
                r['student_name'],
                r['subject'],
                r['question_type'],
                r['response_minutes'],
                r['timeliness_score'],
                r['accuracy_score'],
                r['professionalism_score'],
                r['extension_score'],
                r['total_score']
            ])
        
        # 设置格式
        for col in range(1, len(headers1) + 1):
            ws1.column_dimensions[get_column_letter(col)].width = 15
        
        # Sheet 2: 员工汇总
        ws2 = wb.create_sheet(title="员工汇总")
        headers2 = ['员工姓名', '回复数', '综合得分', '平均及时性', '平均准确性', '平均专业表达', '平均扩展内容', '平均响应时长']
        ws2.append(headers2)
        
        for staff, stats in staff_stats.items():
            ws2.append([
                staff,
                stats['count'],
                round(stats['avg_score'], 1),
                round(stats['avg_timeliness'], 1),
                round(stats['avg_accuracy'], 1),
                round(stats['avg_professionalism'], 1),
                round(stats['avg_extension'], 1),
                round(stats['avg_response_time'], 1)
            ])
        
        for col in range(1, len(headers2) + 1):
            ws2.column_dimensions[get_column_letter(col)].width = 15
        
        # Sheet 3: 科目分布
        ws3 = wb.create_sheet(title="科目分布")
        headers3 = ['科目', '数量', '占比']
        ws3.append(headers3)
        
        subject_counts = {}
        for r in results:
            subject = r['subject']
            subject_counts[subject] = subject_counts.get(subject, 0) + 1
        
        total = len(results)
        for subject, count in sorted(subject_counts.items(), key=lambda x: x[1], reverse=True):
            ws3.append([subject, count, f"{(count/total)*100:.1f}%"])
        
        for col in range(1, len(headers3) + 1):
            ws3.column_dimensions[get_column_letter(col)].width = 15
        
        wb.save(output_path)
        return True
    except Exception as e:
        print(f"生成Excel失败: {e}")
        return False


def generate_summary_text(results, staff_stats, period):
    """生成汇总文本"""
    total_records = len(results)
    staff_count = len(staff_stats)
    avg_score = sum(stats['avg_score'] for stats in staff_stats.values()) / staff_count if staff_count > 0 else 0
    
    summary = f"""
╔══════════════════════════════════════════════════════════════╗
║            {period}工单答疑绩效汇总报告                ║
╠══════════════════════════════════════════════════════════════╣
║  评估范围：{total_records}条答疑记录，{staff_count}位员工             ║
║  全员平均分：{avg_score:.1f}分                                       ║
╚══════════════════════════════════════════════════════════════╝

【员工排名】
"""
    
    sorted_staff = sorted(staff_stats.items(), key=lambda x: x[1]['avg_score'], reverse=True)
    for i, (staff, stats) in enumerate(sorted_staff, 1):
        summary += f"""
  {i}. {staff}
     回复条数：{stats['count']}条
     综合得分：{stats['avg_score']:.1f}分
     平均响应时长：{stats['avg_response_time']:.1f}分钟
"""
    
    summary += """
【评估维度说明】
  - 及时性（20%）：回复响应速度
  - 准确性（35%）：答案正确无误
  - 专业表达（25%）：条理清晰、用词规范
  - 扩展内容（20%）：关联考点、提供技巧
"""
    
    return summary


def main():
    print('='*60)
    print('工单数据评估工具')
    print('='*60)
    
    # 创建输出目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 加载工单数据
    print('[OK] 加载工单数据...')
    df = pd.read_excel(INPUT_FILE)
    print(f'[OK] 加载完成，共 {len(df)} 条记录')
    
    # 评估数据
    print('[OK] 评估数据...')
    results, staff_stats = evaluate_ticket_data(df)
    print(f'[OK] 完成评估，共 {len(results)} 条有效记录')
    
    # 保存评估结果
    results_path = os.path.join(OUTPUT_DIR, 'evaluation_results.json')
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f'[OK] 评估结果已保存: {results_path}')
    
    # 生成报表
    period = datetime.now().strftime('%Y-%m')
    excel_path = os.path.join(OUTPUT_DIR, f'绩效报告_{period}.xlsx')
    if generate_excel_report(results, staff_stats, excel_path, period):
        print(f'[OK] Excel报表已生成: {excel_path}')
    
    # 打印汇总
    print(generate_summary_text(results, staff_stats, period))
    
    # 生成仪表盘
    generate_dashboard(results, staff_stats, OUTPUT_DIR)
    
    print('='*60)
    print('评估完成！')
    print('='*60)


def generate_dashboard(results, staff_stats, output_dir):
    """生成可视化仪表盘"""
    subject_counts = {}
    for r in results:
        subject = r['subject']
        subject_counts[subject] = subject_counts.get(subject, 0) + 1
    
    subject_names = list(subject_counts.keys())
    subject_values = list(subject_counts.values())
    
    # 员工数据
    staff_names = list(staff_stats.keys())
    staff_scores = [round(stats['avg_score'], 1) for stats in staff_stats.values()]
    staff_timeliness = [round(stats['avg_timeliness'], 1) for stats in staff_stats.values()]
    
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>工单评估仪表盘</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, 'Microsoft YaHei', sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 20px; }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        header {{ text-align: center; color: white; padding: 30px 0; }}
        header h1 {{ font-size: 2.5em; margin-bottom: 10px; text-shadow: 2px 2px 4px rgba(0,0,0,0.2); }}
        .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }}
        .card {{ background: white; border-radius: 16px; padding: 25px; box-shadow: 0 10px 40px rgba(0,0,0,0.15); }}
        .card .value {{ font-size: 2.2em; font-weight: bold; color: #333; }}
        .card .label {{ color: #666; font-size: 0.9em; margin-top: 8px; }}
        .charts {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; margin-bottom: 30px; }}
        .chart-card {{ background: white; border-radius: 16px; padding: 25px; box-shadow: 0 10px 40px rgba(0,0,0,0.15); }}
        .chart-card h3 {{ color: #333; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 2px solid #f0f0f0; }}
        .table-card {{ background: white; border-radius: 16px; padding: 25px; box-shadow: 0 10px 40px rgba(0,0,0,0.15); overflow-x: auto; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #f0f0f0; }}
        th {{ background: #f8f9fa; color: #666; }}
        footer {{ text-align: center; color: rgba(255,255,255,0.7); padding: 20px; }}
        @media (max-width: 768px) {{ .charts {{ grid-template-columns: 1fr; }} }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📊 工单答疑评估仪表盘</h1>
            <p>{datetime.now().strftime('%Y年%m月')} | 共 {len(results)} 条工单记录</p>
        </header>
        
        <div class="cards">
            <div class="card"><div class="value">{len(results)}</div><div class="label">工单总数</div></div>
            <div class="card"><div class="value">{len(staff_stats)}</div><div class="label">员工数</div></div>
            <div class="card"><div class="value">{round(sum(s['avg_score'] for s in staff_stats.values())/len(staff_stats) if staff_stats else 0, 1)}</div><div class="label">平均分</div></div>
            <div class="card"><div class="value">{len(subject_counts)}</div><div class="label">科目数</div></div>
        </div>
        
        <div class="charts">
            <div class="chart-card">
                <h3>📊 科目分布</h3>
                <canvas id="subjectChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>📈 员工绩效</h3>
                <canvas id="staffChart"></canvas>
            </div>
        </div>
        
        <div class="table-card">
            <h3>📋 评估明细</h3>
            <table>
                <thead><tr><th>工单编号</th><th>科目</th><th>题型</th><th>响应时长</th><th>综合得分</th></tr></thead>
                <tbody>
                    {''.join([f'<tr><td>{r["ticket_number"]}</td><td>{r["subject"]}</td><td>{r["question_type"]}</td><td>{r["response_minutes"]}分钟</td><td>{r["total_score"]}</td></tr>' for r in results])}
                </tbody>
            </table>
        </div>
        
        <footer>
            <p>工单评估系统 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </footer>
    </div>
    
    <script>
        new Chart(document.getElementById('subjectChart'), {{
            type: 'doughnut',
            data: {{ labels: {json.dumps(subject_names)}, datasets: [{{ data: {json.dumps(subject_values)}, backgroundColor: ['#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe', '#00f2fe'] }}] }},
            options: {{ responsive: true, cutout: '60%' }}
        }});
        new Chart(document.getElementById('staffChart'), {{
            type: 'bar',
            data: {{ labels: {json.dumps(staff_names)}, datasets: [{{ label: '综合得分', data: {json.dumps(staff_scores)}, backgroundColor: '#667eea', borderRadius: 8 }}] }},
            options: {{ responsive: true, scales: {{ y: {{ beginAtZero: true, max: 100 }} }} }}
        }});
    </script>
</body>
</html>'''
    
    dashboard_path = os.path.join(output_dir, 'dashboard.html')
    with open(dashboard_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'[OK] 仪表盘已生成: {dashboard_path}')


if __name__ == '__main__':
    main()
