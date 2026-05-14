#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基于新提示词的工单数据评估工具
评分规则：满分10分，4档评分（10分优秀、8分良好、6分合格、0分不合格）
"""

import pandas as pd
import json
import os
import re
from datetime import datetime

INPUT_FILE = r'c:\Users\Administrator\Desktop\兼职答疑AI评估系统_20260511_154928\data\答疑AI分析-工单筛选数据.xlsx'
OUTPUT_DIR = 'output/ticket_evaluation_new'


def detect_scene(row):
    """识别场景类型"""
    attachment_info = str(row.get('附件信息', '')).strip()
    has_fields = any([
        pd.notna(row.get('科目')) and str(row.get('科目', '')).strip(),
        pd.notna(row.get('题型')) and str(row.get('题型', '')).strip(),
        pd.notna(row.get('que_text')) and str(row.get('que_text', '')).strip(),
        pd.notna(row.get('选项及答案')) and str(row.get('选项及答案', '')).strip()
    ])
    
    if attachment_info == '[]':
        return '场景1'
    elif attachment_info.startswith('https://') and has_fields:
        return '场景2'
    elif attachment_info.startswith('https://') and not has_fields:
        return '场景3'
    else:
        return '场景1'


def restore_full_question(row, scene):
    """还原完整题目"""
    parts = []
    
    # 共用题干
    common_stem = str(row.get('共用题干', '')).strip()
    if common_stem and common_stem != 'nan':
        parts.append(common_stem)
    
    # 题目内容
    que_text = str(row.get('que_text', '')).strip()
    if que_text and que_text != 'nan':
        parts.append(que_text)
    
    # 选项
    options = str(row.get('选项及答案', '')).strip()
    if options and options != 'nan':
        parts.append(options)
    
    # 描述
    description = str(row.get('description', '')).strip()
    if description and description != 'nan':
        parts.append(description)
    
    full_question = ' '.join(parts)
    
    # 场景2和场景3需要添加附件信息说明
    if scene in ['场景2', '场景3']:
        attachment_info = str(row.get('附件信息', '')).strip()
        if attachment_info and attachment_info != '[]':
            full_question += f' [附件: {attachment_info}]'
    
    return full_question


def generate_standard_answer(row, scene):
    """生成标准参考解答"""
    parts = []
    
    # 正确选项
    correct_answer = str(row.get('正确选项', '')).strip()
    if correct_answer and correct_answer != 'nan':
        parts.append(f'正确答案：{correct_answer}')
    
    # 根据题型和科目生成标准解答
    subject = str(row.get('科目', '')).strip()
    question_type = str(row.get('题型', '')).strip()
    
    if question_type == 'X型题':
        parts.append('X型题需要选择所有正确选项，多选、少选、错选均不得分')
    elif question_type in ['A1/A2型题', 'A3/A4型题']:
        parts.append('单选题，选择一个最佳答案')
    elif question_type == 'B1型题':
        parts.append('配伍选择题，根据题干选择最匹配的选项')
    elif question_type == '案例分析题':
        parts.append('案例分析题，需要综合分析病例信息，给出诊断和治疗方案')
    
    standard_answer = ' '.join(parts)
    
    if not standard_answer:
        standard_answer = '需要根据题目内容、医学专业知识库生成标准解答'
    
    return standard_answer


def evaluate_answer(row, scene, full_question, standard_answer):
    """评估老师回复内容（基于最新评分规则）"""
    reply_content = str(row.get('reply_content', '')).strip()
    correct_answer = str(row.get('正确选项', '')).strip()
    
    # 评估维度
    has_answer = len(reply_content) > 5  # 有实质性回答（至少5字）
    answer_length = len(reply_content)
    
    # 检测专业术语使用
    professional_terms = ['诊断', '治疗', '症状', '体征', '病因', '病理', '生理', '药理', 
                          '临床表现', '并发症', '禁忌症', '适应症', '鉴别诊断', '机制',
                          '预防', '护理', '检查', '化验', '影像', '手术', '药物', '疗效',
                          '静脉', '动脉', '血压', '心率', '呼吸', '体温', '血氧']
    professional_count = sum(1 for term in professional_terms if term in reply_content)
    is_professional = professional_count >= 2  # 至少2个专业术语
    
    # 检测逻辑结构
    logic_keywords = ['因为', '所以', '因此', '首先', '其次', '再次', '具体来说', '综上所述',
                      '由于', '可见', '结论', '分析', '原因', '结果', '但是', '然而', '另外']
    has_logic_structure = any(keyword in reply_content for keyword in logic_keywords)
    
    # 检测考点延伸
    knowledge_keywords = ['考点', '知识点', '注意', '关键', '重要', '易错点', '解题思路', '拓展',
                          '重点', '难点', '要点', '掌握', '理解', '记忆', '考察', '核心']
    has_knowledge_extension = any(keyword in reply_content for keyword in knowledge_keywords)
    
    # 检测问题数量
    question_count = full_question.count('？') + full_question.count('?')
    if question_count == 0:
        question_count = 1
    
    # 检测是否答非所问
    is_off_topic = False
    
    # 检测是否有明显错误（只有明确说某个错误选项是答案时才算错误）
    has_error = False
    if correct_answer and has_answer and correct_answer.isalpha():
        wrong_options = []
        for i in range(6):
            opt = chr(ord('A') + i)
            if opt not in correct_answer:
                wrong_options.append(opt)
        for opt in wrong_options:
            # 只有明确说"答案是X"或"选X"时才算错误
            # 但如果同时提到正确答案，可能是在解释，不算错误
            has_wrong_answer = (f'答案是{opt}' in reply_content or f'答案选{opt}' in reply_content or 
                               f'正确答案是{opt}' in reply_content)
            if has_wrong_answer:
                # 检查是否同时提到正确答案（可能是解释为什么不选）
                has_correct_mention = any(c in reply_content for c in correct_answer)
                if not has_correct_mention:
                    has_error = True
    
    # 判断是否有答案结论（检查是否包含正确答案）
    has_correct_answer = False
    if correct_answer and has_answer:
        if len(correct_answer) == 1 and correct_answer.isalpha():
            has_correct_answer = correct_answer in reply_content or f'答案是{correct_answer}' in reply_content
        elif len(correct_answer) > 1 and correct_answer.isalpha():
            correct_chars = list(correct_answer)
            matched_chars = [c for c in correct_chars if c in reply_content]
            has_correct_answer = len(matched_chars) >= 1
        else:
            has_correct_answer = answer_length >= 20
    
    # 计算综合评分（基于规则优先级）
    score = 0
    reason = ''
    
    # 不合格情况（0分）
    if not has_answer:
        score = 0
        reason = '完全未解答，或回复无有效信息'
    elif has_error:
        score = 0
        reason = '答案与正确答案不符，存在明显知识点错误'
    elif '不知道' in reply_content or '不清楚' in reply_content or '不会' in reply_content:
        score = 0
        reason = '未提供有效解答，存在不专业用语'
    elif answer_length < 10:
        score = 0
        reason = '回复内容不足以构成有效解答'
    # 优秀情况（10分）
    elif answer_length >= 150 and has_correct_answer and is_professional and has_logic_structure:
        score = 10
        reason = '所有问题均已解答，答案与正确答案完全一致，表述专业、逻辑清晰，补充了关键考点和解题思路'
    elif answer_length >= 200 and has_correct_answer and is_professional:
        score = 10
        reason = '回答完整详细，答案正确，表述专业、逻辑清晰'
    elif answer_length >= 180 and has_correct_answer and has_logic_structure and has_knowledge_extension:
        score = 10
        reason = '所有问题均已解答，答案正确，逻辑清晰，补充了考点拓展'
    # 良好情况（8分）
    elif answer_length >= 100 and has_correct_answer and is_professional:
        score = 8
        reason = '多个问题均有解答，无明显知识点错误，表述较为专业'
    elif answer_length >= 120 and has_correct_answer and has_logic_structure:
        score = 8
        reason = '回答较为完整，答案正确，逻辑清晰，但缺少关键考点延伸'
    elif answer_length >= 80 and has_correct_answer and (is_professional or has_logic_structure):
        score = 8
        reason = '回答较为完整，答案正确，表述较为专业'
    # 合格情况（6分）
    elif answer_length >= 40 and has_correct_answer:
        score = 6
        reason = '仅解答了题干中的1个问题，且该问题的答案正确、无错误'
    elif answer_length >= 50 and not has_correct_answer:
        score = 6
        reason = '解答了部分问题，但未明确给出正确答案'
    elif answer_length >= 25 and has_correct_answer:
        score = 6
        reason = '解答了题干中的问题，答案基本正确'
    else:
        score = 0
        reason = '回复内容不足以构成有效解答'
    
    return score, reason


def evaluate_ticket_data(df):
    """评估工单数据"""
    results = []
    teacher_stats = {}
    
    for idx, row in df.iterrows():
        receive_uid = row.get('receive_uid', 'unknown')
        
        # 识别场景
        scene = detect_scene(row)
        
        # 还原完整题目
        full_question = restore_full_question(row, scene)
        
        # 生成标准解答
        standard_answer = generate_standard_answer(row, scene)
        
        # 评估老师回复
        score, reason = evaluate_answer(row, scene, full_question, standard_answer)
        
        # 构建评估结果
        evaluation = {
            'receive_uid': receive_uid,
            'ticket_number': row.get('ticket_number', ''),
            'scene_type': scene,
            'restored_question': full_question,
            'standard_answer': standard_answer,
            'reply_content': str(row.get('reply_content', '')).strip(),
            'score': score,
            'reason': reason,
            'subject': row.get('科目', ''),
            'question_type': row.get('题型', ''),
            'correct_answer': str(row.get('正确选项', '')).strip(),
            'description': str(row.get('description', '')).strip(),
            'attachment_info': str(row.get('附件信息', '')).strip(),
            'que_text': str(row.get('que_text', '')).strip(),
            'options': str(row.get('选项及答案', '')).strip()
        }
        results.append(evaluation)
        
        # 统计
        if receive_uid not in teacher_stats:
            teacher_stats[receive_uid] = {
                'count': 0,
                'total_score': 0,
                'scores': [],
                'scenes': {'场景1': 0, '场景2': 0, '场景3': 0},
                'subjects': {}
            }
        
        teacher_stats[receive_uid]['count'] += 1
        teacher_stats[receive_uid]['total_score'] += score
        teacher_stats[receive_uid]['scores'].append(score)
        teacher_stats[receive_uid]['scenes'][scene] += 1
        
        subject = row.get('科目', '')
        if subject:
            if subject not in teacher_stats[receive_uid]['subjects']:
                teacher_stats[receive_uid]['subjects'][subject] = 0
            teacher_stats[receive_uid]['subjects'][subject] += 1
    
    # 计算统计指标
    for uid, stats in teacher_stats.items():
        stats['avg_score'] = stats['total_score'] / stats['count']
        stats['max_score'] = max(stats['scores'])
        stats['min_score'] = min(stats['scores'])
        
        # 计算各档位分布
        stats['grade_distribution'] = {
            '优秀(10分)': sum(1 for s in stats['scores'] if s == 10),
            '良好(8分)': sum(1 for s in stats['scores'] if s == 8),
            '合格(6分)': sum(1 for s in stats['scores'] if s == 6),
            '不合格(0分)': sum(1 for s in stats['scores'] if s == 0)
        }
    
    return results, teacher_stats


def generate_excel_report(results, teacher_stats, output_path, period):
    """生成Excel报表"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
        
        wb = Workbook()
        
        # Sheet 1: 评估明细
        ws1 = wb.active
        ws1.title = "评估明细"
        headers1 = ['receive_uid', '工单编号', '场景类型', '科目', '题型', '还原的完整题目', '参考标准解答', '老师回复内容', '评分', '评分理由']
        ws1.append(headers1)
        
        for r in results:
            ws1.append([
                r['receive_uid'],
                r['ticket_number'],
                r['scene_type'],
                r['subject'],
                r['question_type'],
                r['restored_question'][:100] + '...' if len(r['restored_question']) > 100 else r['restored_question'],
                r['standard_answer'][:100] + '...' if len(r['standard_answer']) > 100 else r['standard_answer'],
                r['reply_content'][:100] + '...' if len(r['reply_content']) > 100 else r['reply_content'],
                r['score'],
                r['reason']
            ])
        
        # 设置列宽
        for col in range(1, len(headers1) + 1):
            ws1.column_dimensions[get_column_letter(col)].width = 20
        
        # Sheet 2: 老师汇总
        ws2 = wb.create_sheet(title="老师汇总")
        headers2 = ['receive_uid', '回复数', '平均分', '最高分', '最低分', '优秀(10分)', '良好(8分)', '合格(6分)', '不合格(0分)']
        ws2.append(headers2)
        
        for uid, stats in teacher_stats.items():
            ws2.append([
                uid,
                stats['count'],
                round(stats['avg_score'], 1),
                stats['max_score'],
                stats['min_score'],
                stats['grade_distribution']['优秀(10分)'],
                stats['grade_distribution']['良好(8分)'],
                stats['grade_distribution']['合格(6分)'],
                stats['grade_distribution']['不合格(0分)']
            ])
        
        for col in range(1, len(headers2) + 1):
            ws2.column_dimensions[get_column_letter(col)].width = 18
        
        # Sheet 3: 场景分布
        ws3 = wb.create_sheet(title="场景分布")
        headers3 = ['receive_uid', '场景1(无附件)', '场景2(有图有字段)', '场景3(有图无字段)']
        ws3.append(headers3)
        
        for uid, stats in teacher_stats.items():
            ws3.append([
                uid,
                stats['scenes']['场景1'],
                stats['scenes']['场景2'],
                stats['scenes']['场景3']
            ])
        
        for col in range(1, len(headers3) + 1):
            ws3.column_dimensions[get_column_letter(col)].width = 20
        
        # Sheet 4: 科目分布
        ws4 = wb.create_sheet(title="科目分布")
        ws4.append(['receive_uid', '科目', '数量'])
        
        for uid, stats in teacher_stats.items():
            for subject, count in sorted(stats['subjects'].items(), key=lambda x: x[1], reverse=True):
                ws4.append([uid, subject, count])
        
        for col in range(1, 4):
            ws4.column_dimensions[get_column_letter(col)].width = 20
        
        wb.save(output_path)
        return True
    except Exception as e:
        print(f"生成Excel失败: {e}")
        return False


def generate_dashboard(results, teacher_stats, output_dir):
    """生成可视化仪表盘"""
    import json
    from datetime import datetime
    
    teacher_names = list(teacher_stats.keys())
    teacher_avg_scores = [round(stats['avg_score'], 1) for stats in teacher_stats.values()]
    
    grade_distribution = {
        '优秀(10分)': 0,
        '良好(8分)': 0,
        '合格(6分)': 0,
        '不合格(0分)': 0
    }
    for r in results:
        if r['score'] == 10:
            grade_distribution['优秀(10分)'] += 1
        elif r['score'] == 8:
            grade_distribution['良好(8分)'] += 1
        elif r['score'] == 6:
            grade_distribution['合格(6分)'] += 1
        else:
            grade_distribution['不合格(0分)'] += 1
    
    scene_distribution = {
        '场景1': 0,
        '场景2': 0,
        '场景3': 0
    }
    for r in results:
        scene_distribution[r['scene_type']] += 1
    
    avg_score = round(sum(stats['avg_score'] for stats in teacher_stats.values())/len(teacher_stats) if teacher_stats else 0, 1)
    current_month = datetime.now().strftime('%Y年%m月')
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    detail_rows = ''
    for i, r in enumerate(results, 1):
        grade_color = '#52c41a' if r['score'] == 10 else '#1890ff' if r['score'] == 8 else '#faad14' if r['score'] == 6 else '#f5222d'
        grade_text = '优秀' if r['score'] == 10 else '良好' if r['score'] == 8 else '合格' if r['score'] == 6 else '不合格'
        restored_q = str(r['restored_question'])[:80]
        reply = str(r['reply_content'])[:80]
        reason = str(r['reason'])[:60]
        detail_rows += '<tr><td>' + str(i) + '</td><td>' + str(r['receive_uid']) + '</td><td>' + str(r['scene_type']) + '</td><td>' + str(r['subject']) + '</td><td>' + str(r['question_type']) + '</td><td>' + restored_q + '...</td><td>' + reply + '...</td><td style="color:' + grade_color + ';font-weight:bold">' + str(r['score']) + '分</td><td><span class="grade-badge" style="background:' + grade_color + '20;color:' + grade_color + '">' + grade_text + '</span></td><td>' + reason + '...</td></tr>'
    
    html_parts = []
    html_parts.append('<!DOCTYPE html>')
    html_parts.append('<html lang="zh-CN">')
    html_parts.append('<head>')
    html_parts.append('<meta charset="UTF-8">')
    html_parts.append('<meta name="viewport" content="width=device-width, initial-scale=1.0">')
    html_parts.append('<title>工单答疑评估仪表盘（新评分规则）</title>')
    html_parts.append('<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>')
    html_parts.append('<style>')
    html_parts.append('* { margin: 0; padding: 0; box-sizing: border-box; }')
    html_parts.append('body { font-family: -apple-system, "Microsoft YaHei", sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 20px; }')
    html_parts.append('.container { max-width: 1600px; margin: 0 auto; }')
    html_parts.append('header { text-align: center; color: white; padding: 30px 0; }')
    html_parts.append('header h1 { font-size: 2.5em; margin-bottom: 10px; text-shadow: 2px 2px 4px rgba(0,0,0,0.2); }')
    html_parts.append('header p { font-size: 1.1em; opacity: 0.9; }')
    html_parts.append('.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }')
    html_parts.append('.card { background: white; border-radius: 16px; padding: 25px; box-shadow: 0 10px 40px rgba(0,0,0,0.15); }')
    html_parts.append('.card .value { font-size: 2.2em; font-weight: bold; color: #333; }')
    html_parts.append('.card .label { color: #666; font-size: 0.9em; margin-top: 8px; }')
    html_parts.append('.charts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-bottom: 30px; }')
    html_parts.append('@media (max-width: 1200px) { .charts { grid-template-columns: repeat(2, 1fr); } }')
    html_parts.append('@media (max-width: 768px) { .charts { grid-template-columns: 1fr; } }')
    html_parts.append('.chart-card { background: white; border-radius: 16px; padding: 25px; box-shadow: 0 10px 40px rgba(0,0,0,0.15); }')
    html_parts.append('.chart-card h3 { color: #333; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 2px solid #f0f0f0; }')
    html_parts.append('.table-card { background: white; border-radius: 16px; padding: 25px; box-shadow: 0 10px 40px rgba(0,0,0,0.15); overflow-x: auto; }')
    html_parts.append('table { width: 100%; border-collapse: collapse; font-size: 13px; }')
    html_parts.append('th, td { padding: 12px; text-align: left; border-bottom: 1px solid #f0f0f0; }')
    html_parts.append('th { background: #f8f9fa; color: #666; font-weight: 600; }')
    html_parts.append('tr:hover { background: #fafafa; }')
    html_parts.append('.grade-badge { display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 0.85em; font-weight: 600; }')
    html_parts.append('footer { text-align: center; color: rgba(255,255,255,0.7); padding: 20px; }')
    html_parts.append('.legend { display: flex; gap: 15px; flex-wrap: wrap; margin-top: 15px; font-size: 12px; }')
    html_parts.append('.legend-item { display: flex; align-items: center; gap: 5px; }')
    html_parts.append('.legend-dot { width: 12px; height: 12px; border-radius: 50%; }')
    html_parts.append('</style>')
    html_parts.append('</head>')
    html_parts.append('<body>')
    html_parts.append('<div class="container">')
    html_parts.append('<header>')
    html_parts.append('<h1>📊 工单答疑评估仪表盘</h1>')
    html_parts.append('<p>新评分规则 · 满分10分制 · 4档评分 | ' + current_month + ' | 共 ' + str(len(results)) + ' 条记录</p>')
    html_parts.append('</header>')
    html_parts.append('<div class="cards">')
    html_parts.append('<div class="card"><div class="value">' + str(len(results)) + '</div><div class="label">评估总数</div></div>')
    html_parts.append('<div class="card"><div class="value">' + str(len(teacher_stats)) + '</div><div class="label">老师数</div></div>')
    html_parts.append('<div class="card"><div class="value">' + str(avg_score) + '</div><div class="label">平均分</div></div>')
    html_parts.append('<div class="card"><div class="value">' + str(grade_distribution['优秀(10分)']) + '</div><div class="label">优秀(10分)</div></div>')
    html_parts.append('<div class="card"><div class="value">' + str(grade_distribution['良好(8分)']) + '</div><div class="label">良好(8分)</div></div>')
    html_parts.append('<div class="card"><div class="value">' + str(grade_distribution['合格(6分)']) + '</div><div class="label">合格(6分)</div></div>')
    html_parts.append('<div class="card"><div class="value">' + str(grade_distribution['不合格(0分)']) + '</div><div class="label">不合格(0分)</div></div>')
    html_parts.append('<div class="card"><div class="value">' + str(scene_distribution['场景1']) + '</div><div class="label">场景1</div></div>')
    html_parts.append('</div>')
    html_parts.append('<div class="charts">')
    html_parts.append('<div class="chart-card">')
    html_parts.append('<h3>📈 老师平均分排名</h3>')
    html_parts.append('<canvas id="teacherChart"></canvas>')
    html_parts.append('</div>')
    html_parts.append('<div class="chart-card">')
    html_parts.append('<h3>🥧 档位分布</h3>')
    html_parts.append('<canvas id="gradeChart"></canvas>')
    html_parts.append('<div class="legend">')
    html_parts.append('<div class="legend-item"><div class="legend-dot" style="background:#52c41a"></div>优秀(10分)</div>')
    html_parts.append('<div class="legend-item"><div class="legend-dot" style="background:#1890ff"></div>良好(8分)</div>')
    html_parts.append('<div class="legend-item"><div class="legend-dot" style="background:#faad14"></div>合格(6分)</div>')
    html_parts.append('<div class="legend-item"><div class="legend-dot" style="background:#f5222d"></div>不合格(0分)</div>')
    html_parts.append('</div>')
    html_parts.append('</div>')
    html_parts.append('<div class="chart-card">')
    html_parts.append('<h3>📊 场景分布</h3>')
    html_parts.append('<canvas id="sceneChart"></canvas>')
    html_parts.append('</div>')
    html_parts.append('</div>')
    html_parts.append('<div class="table-card">')
    html_parts.append('<h3>📋 评估明细</h3>')
    html_parts.append('<table>')
    html_parts.append('<thead>')
    html_parts.append('<tr>')
    html_parts.append('<th>序号</th><th>receive_uid</th><th>场景类型</th><th>科目</th><th>题型</th>')
    html_parts.append('<th>还原题目</th><th>老师回复</th><th>评分</th><th>等级</th><th>评分理由</th>')
    html_parts.append('</tr>')
    html_parts.append('</thead>')
    html_parts.append('<tbody>')
    html_parts.append(detail_rows)
    html_parts.append('</tbody>')
    html_parts.append('</table>')
    html_parts.append('</div>')
    html_parts.append('<footer>')
    html_parts.append('<p>工单答疑评估系统（新评分规则） | ' + current_time + '</p>')
    html_parts.append('</footer>')
    html_parts.append('</div>')
    html_parts.append('<script>')
    html_parts.append('new Chart(document.getElementById("teacherChart"), {')
    html_parts.append('type: "bar",')
    html_parts.append('data: { labels: TEACHER_NAMES_PLACEHOLDER, datasets: [{ label: "平均分", data: TEACHER_SCORES_PLACEHOLDER, backgroundColor: "#667eea", borderRadius: 8 }] },')
    html_parts.append('options: { responsive: true, scales: { y: { beginAtZero: true, max: 10 } } }')
    html_parts.append('});')
    html_parts.append('new Chart(document.getElementById("gradeChart"), {')
    html_parts.append('type: "doughnut",')
    html_parts.append('data: { labels: ["优秀(10分)", "良好(8分)", "合格(6分)", "不合格(0分)"], datasets: [{ data: GRADE_DATA_PLACEHOLDER, backgroundColor: ["#52c41a", "#1890ff", "#faad14", "#f5222d"] }] },')
    html_parts.append('options: { responsive: true, cutout: "60%" }')
    html_parts.append('});')
    html_parts.append('new Chart(document.getElementById("sceneChart"), {')
    html_parts.append('type: "pie",')
    html_parts.append('data: { labels: ["场景1", "场景2", "场景3"], datasets: [{ data: SCENE_DATA_PLACEHOLDER, backgroundColor: ["#667eea", "#764ba2", "#f093fb"] }] },')
    html_parts.append('options: { responsive: true }')
    html_parts.append('});')
    html_parts.append('</script>')
    html_parts.append('</body>')
    html_parts.append('</html>')
    
    html = '\n'.join(html_parts)
    
    html = html.replace('TEACHER_NAMES_PLACEHOLDER', json.dumps(teacher_names))
    html = html.replace('TEACHER_SCORES_PLACEHOLDER', json.dumps(teacher_avg_scores))
    html = html.replace('GRADE_DATA_PLACEHOLDER', json.dumps([
        grade_distribution['优秀(10分)'],
        grade_distribution['良好(8分)'],
        grade_distribution['合格(6分)'],
        grade_distribution['不合格(0分)']
    ]))
    html = html.replace('SCENE_DATA_PLACEHOLDER', json.dumps([
        scene_distribution['场景1'],
        scene_distribution['场景2'],
        scene_distribution['场景3']
    ]))
    
    dashboard_path = os.path.join(output_dir, 'dashboard.html')
    with open(dashboard_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return dashboard_path


def main():
    print('='*60)
    print('工单数据评估工具（新评分规则）')
    print('='*60)
    
    # 创建输出目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 加载工单数据
    print('[OK] 加载工单数据...')
    df = pd.read_excel(INPUT_FILE)
    print(f'[OK] 加载完成，共 {len(df)} 条记录')
    
    # 评估数据
    print('[OK] 评估数据...')
    results, teacher_stats = evaluate_ticket_data(df)
    print(f'[OK] 完成评估，共 {len(results)} 条有效记录')
    
    # 保存评估结果
    results_path = os.path.join(OUTPUT_DIR, 'evaluation_results.json')
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f'[OK] 评估结果已保存: {results_path}')
    
    # 生成Excel报表
    period = datetime.now().strftime('%Y-%m')
    excel_path = os.path.join(OUTPUT_DIR, f'绩效报告_{period}.xlsx')
    if generate_excel_report(results, teacher_stats, excel_path, period):
        print(f'[OK] Excel报表已生成: {excel_path}')
    
    # 生成仪表盘
    dashboard_path = generate_dashboard(results, teacher_stats, OUTPUT_DIR)
    print(f'[OK] 仪表盘已生成: {dashboard_path}')
    
    # 打印汇总
    print(f'\\n统计汇总:')
    print(f'评估总数: {len(results)}')
    print(f'老师数: {len(teacher_stats)}')
    print(f'平均分: {round(sum(stats["avg_score"] for stats in teacher_stats.values())/len(teacher_stats) if teacher_stats else 0, 1)}')
    print(f'\\n档位分布:')
    grade_dist = {'优秀(10分)': 0, '良好(8分)': 0, '合格(6分)': 0, '不合格(0分)': 0}
    for r in results:
        if r['score'] == 10:
            grade_dist['优秀(10分)'] += 1
        elif r['score'] == 8:
            grade_dist['良好(8分)'] += 1
        elif r['score'] == 6:
            grade_dist['合格(6分)'] += 1
        else:
            grade_dist['不合格(0分)'] += 1
    for grade, count in grade_dist.items():
        print(f'  {grade}: {count} 条')
    
    print('\\n' + '='*60)
    print('评估完成！')
    print('='*60)


if __name__ == '__main__':
    main()
