# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 评估引擎
基于规则的评估 + AI辅助评分
"""
import json
import sys
import re
from datetime import datetime
from collections import defaultdict
sys.stdout.reconfigure(encoding='utf-8')

# 读取有效答疑记录
with open('output/effective_answers.json', 'r', encoding='utf-8') as f:
    answers = json.load(f)

# 评估函数（基于规则的评估）
def evaluate_answer(sender, question, answer):
    """
    评估答疑质量
    返回: dict with scores
    """
    scores = {
        'accuracy': 0,      # 准确性 (35分)
        'professionalism': 0, # 专业表达 (25分)
        'extension': 0,     # 扩展内容 (20分)
        'completeness': 0  # 完整性 (20分)
    }
    strengths = []
    weaknesses = []
    
    # 1. 准确性评估
    # 检查是否有明确的答案标记
    has_answer = bool(re.search(r'答案[ABCDE]|[选答]项?[ABCDE]', answer))
    has_formula = '＝' in answer or '=' in answer or '计算' in answer
    has_explanation = len(answer) > 100  # 有详细解释
    
    if has_answer:
        scores['accuracy'] += 20
        strengths.append('给出了明确答案')
    if has_formula:
        scores['accuracy'] += 10
        strengths.append('包含计算过程')
    if has_explanation:
        scores['accuracy'] += 5
    else:
        weaknesses.append('解释过于简略')
    
    # 2. 专业表达评估
    # 检查医学术语
    medical_terms = ['肺炎', '高血压', '脱水', '感染', '护理', '诊断', '治疗', 
                     '体温', '热型', '病因', '机制', '症状', '体征', '禁忌', '并发症']
    term_count = sum(1 for term in medical_terms if term in answer)
    
    if term_count >= 3:
        scores['professionalism'] += 15
        strengths.append('使用专业医学术语')
    elif term_count >= 1:
        scores['professionalism'] += 10
    
    # 检查条理性（是否有编号/列表）
    has_list = bool(re.search(r'\d+\.|、|；', answer))
    if has_list:
        scores['professionalism'] += 10
        strengths.append('条理清晰')
    
    # 3. 扩展内容评估
    # 检查是否有考试技巧/口诀
    has_tips = any(kw in answer for kw in ['考试', '答题', '记忆', '口诀', '技巧', '关键'])
    if has_tips:
        scores['extension'] += 10
        strengths.append('提供考试技巧')
    
    # 检查是否有延伸知识点
    has_extension = any(kw in answer for kw in ['相关', '其他', '常见', '注意', '区别'])
    if has_extension:
        scores['extension'] += 5
    
    # 检查字数（扩展内容的充分性）
    if len(answer) > 200:
        scores['extension'] += 5
        strengths.append('内容详实')
    elif len(answer) < 50:
        weaknesses.append('内容过于简短')
        scores['extension'] -= 5
    
    # 4. 完整性评估
    # 检查是否回答了问题的多个方面
    aspects = 0
    if '为什么' in answer or '原因' in answer:
        aspects += 1
    if '是什么' in answer or '定义' in answer:
        aspects += 1
    if '怎么办' in answer or '处理' in answer or '治疗' in answer:
        aspects += 1
    if '区别' in answer or '不同' in answer:
        aspects += 1
    
    if aspects >= 2:
        scores['completeness'] += 15
        strengths.append('多角度解答')
    elif aspects == 1:
        scores['completeness'] += 10
    else:
        scores['completeness'] += 5
        weaknesses.append('解答角度单一')
    
    # 确保分数在0-100范围内
    for key in scores:
        scores[key] = max(0, min(100, scores[key]))
    
    # 计算加权总分
    total = scores['accuracy'] * 0.35 + scores['professionalism'] * 0.25 + scores['extension'] * 0.20 + scores['completeness'] * 0.20
    
    # 确定等级
    if total >= 90:
        grade = '优秀'
    elif total >= 80:
        grade = '良好'
    elif total >= 70:
        grade = '合格'
    elif total >= 60:
        grade = '需改进'
    else:
        grade = '不合格'
    
    # 生成建议
    suggestion = ''
    if scores['extension'] < 60:
        suggestion += '建议增加相关考点延伸；'
    if scores['completeness'] < 60:
        suggestion += '建议从多角度解答问题；'
    if len(answer) < 80:
        suggestion += '建议增加详细解释。'
    
    return {
        'accuracy': scores['accuracy'],
        'professionalism': scores['professionalism'],
        'extension': scores['extension'],
        'completeness': scores['completeness'],
        'total_score': round(total, 1),
        'grade': grade,
        'strengths': strengths[:3],
        'weaknesses': weaknesses[:3],
        'suggestion': suggestion if suggestion else '继续保持'
    }

# 执行评估
print("=" * 70)
print("兼职答疑AI评估报告 - 阿虎医考群")
print("评估日期:", datetime.now().strftime("%Y-%m-%d %H:%M"))
print("=" * 70)
print()

results = []
for i, item in enumerate(answers):
    result = evaluate_answer(item['sender'], item['question'], item['answer'])
    result['id'] = i + 1
    result['staff_name'] = item['sender']
    result['answer_preview'] = item['answer'][:60] + '...'
    results.append(result)

# 输出详细结果
print("【详细评估结果】")
print()
for r in results:
    print(f"#{r['id']:02d} | {r['staff_name']}")
    print(f"   总分: {r['total_score']:.1f} | 等级: {r['grade']}")
    print(f"   准确性:{r['accuracy']:.0f} | 专业表达:{r['professionalism']:.0f} | 扩展:{r['extension']:.0f} | 完整性:{r['completeness']:.0f}")
    if r['strengths']:
        print(f"   优点: {'; '.join(r['strengths'])}")
    if r['suggestion'] and r['suggestion'] != '继续保持':
        print(f"   建议: {r['suggestion']}")
    print()

# 按人员汇总
print("=" * 70)
print("【按人员汇总】")
print()

staff_stats = defaultdict(lambda: {'count': 0, 'total_score': 0, 'grades': []})
for r in results:
    staff = r['staff_name']
    staff_stats[staff]['count'] += 1
    staff_stats[staff]['total_score'] += r['total_score']
    staff_stats[staff]['grades'].append(r['grade'])

print(f"{'姓名':<25} | {'答疑数':<6} | {'平均分':<8} | {'优秀':<4} | {'良好':<4} | {'合格':<4} | {'需改进':<4}")
print("-" * 70)

for staff, stats in sorted(staff_stats.items(), key=lambda x: x[1]['total_score'], reverse=True):
    avg = stats['total_score'] / stats['count']
    grades = stats['grades']
    print(f"{staff:<25} | {stats['count']:<6} | {avg:<8.1f} | {grades.count('优秀'):<4} | {grades.count('良好'):<4} | {grades.count('合格'):<4} | {grades.count('需改进'):<4}")

# 保存结果
with open('output/evaluation_results.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print()
print("=" * 70)
print("【评估总结】")
print()

total_count = len(results)
total_avg = sum(r['total_score'] for r in results) / total_count
excellent = sum(1 for r in results if r['grade'] == '优秀')
good = sum(1 for r in results if r['grade'] == '良好')
pass_count = sum(1 for r in results if r['grade'] == '合格')
need_improve = sum(1 for r in results if r['grade'] in ['需改进', '不合格'])

print(f"总答疑数: {total_count}条")
print(f"平均得分: {total_avg:.1f}分")
print(f"优秀率: {excellent/total_count*100:.1f}% ({excellent}条)")
print(f"良好率: {good/total_count*100:.1f}% ({good}条)")
print(f"合格率: {pass_count/total_count*100:.1f}% ({pass_count}条)")
print(f"需改进: {need_improve/total_count*100:.1f}% ({need_improve}条)")
print()
print("详细结果已保存到: output/evaluation_results.json")
