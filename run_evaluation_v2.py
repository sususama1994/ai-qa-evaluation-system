# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 评估引擎 (改进版)
基于实际答疑质量调整评分标准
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

def evaluate_answer_v2(sender, question, answer):
    """
    评估答疑质量 (改进版)
    基于实际答疑内容的合理评估
    """
    scores = {
        'accuracy': 0,      # 准确性 (35分)
        'professionalism': 0, # 专业表达 (25分)
        'extension': 0,     # 扩展内容 (20分)
        'completeness': 0  # 完整性 (20分)
    }
    strengths = []
    weaknesses = []
    
    # 1. 准确性评估 (满分35)
    has_answer = bool(re.search(r'答案[ABCDE]|[选答]项?[ABCDE]|[选答][ABCDE]', answer))
    has_correct = '正确' in answer or '错误' in answer or '对' in answer or '错' in answer
    has_formula = '＝' in answer or '=' in answer or '计算' in answer or '%' in answer
    has_explanation = len(answer) > 50
    has_detail = len(answer) > 150  # 详细解释
    has_reason = any(kw in answer for kw in ['因为', '由于', '所以', '原因', '依据', '原则'])
    
    if has_answer:
        scores['accuracy'] += 15
        strengths.append('给出明确答案')
    if has_correct:
        scores['accuracy'] += 5
    if has_formula:
        scores['accuracy'] += 10
        strengths.append('包含计算过程')
    if has_explanation:
        scores['accuracy'] += 10
    if has_reason:
        scores['accuracy'] += 5
        strengths.append('有原理解释')
    
    # 2. 专业表达评估 (满分25)
    medical_terms = ['肺炎', '高血压', '脱水', '感染', '护理', '诊断', '治疗', 
                     '体温', '热型', '病因', '机制', '症状', '体征', '禁忌', 
                     '并发症', '出血', '惊厥', '休克', '水肿', '缺氧', '炎症',
                     '结核', '结石', '疝', '妊娠', '分娩', '妇科', '儿科']
    term_count = sum(1 for term in medical_terms if term in answer)
    
    if term_count >= 2:
        scores['professionalism'] += 15
        strengths.append('使用专业术语')
    elif term_count >= 1:
        scores['professionalism'] += 10
    
    # 条理性
    has_list = bool(re.search(r'\d+\.|、|；|\n', answer))
    if has_list:
        scores['professionalism'] += 10
        strengths.append('条理清晰')
    
    # 3. 扩展内容评估 (满分20)
    has_tips = any(kw in answer for kw in ['考试', '答题', '记忆', '口诀', '技巧', '关键', '注意', '重点'])
    if has_tips:
        scores['extension'] += 8
        strengths.append('提供考试技巧')
    
    has_extension = any(kw in answer for kw in ['相关', '其他', '常见', '区别', '例如', '比如', '如'])
    if has_extension:
        scores['extension'] += 6
    
    # 内容详实程度
    if len(answer) > 150:
        scores['extension'] += 6
        strengths.append('内容详实')
    elif len(answer) > 80:
        scores['extension'] += 3
    
    # 4. 完整性评估 (满分20)
    aspects = 0
    if has_reason:
        aspects += 1
    if has_answer:
        aspects += 1
    if has_tips:
        aspects += 1
    if has_extension:
        aspects += 1
    
    if aspects >= 3:
        scores['completeness'] += 15
        strengths.append('解答全面')
    elif aspects == 2:
        scores['completeness'] += 12
    else:
        scores['completeness'] += 8
    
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
    if scores['extension'] < 50:
        suggestion += '建议增加相关考点延伸和记忆技巧；'
    if len(answer) < 80:
        suggestion += '建议增加详细解释；'
    if not has_reason:
        suggestion += '建议说明判断依据。'
    
    return {
        'accuracy': scores['accuracy'],
        'professionalism': scores['professionalism'],
        'extension': scores['extension'],
        'completeness': scores['completeness'],
        'total_score': round(total, 1),
        'grade': grade,
        'strengths': strengths[:4],
        'weaknesses': weaknesses[:3],
        'suggestion': suggestion if suggestion else '继续保持高质量答疑'
    }

# 执行评估
print("=" * 70)
print("兼职答疑AI评估报告 - 阿虎医考群")
print("评估日期:", datetime.now().strftime("%Y-%m-%d %H:%M"))
print("=" * 70)
print()

results = []
for i, item in enumerate(answers):
    result = evaluate_answer_v2(item['sender'], item['question'], item['answer'])
    result['id'] = i + 1
    result['staff_name'] = item['sender']
    result['answer_preview'] = item['answer'][:80] + '...'
    result['answer_length'] = len(item['answer'])
    results.append(result)

# 输出详细结果
print("【详细评估结果】")
print()
for r in results:
    print(f"#{r['id']:02d} | {r['staff_name']}")
    print(f"   答案长度: {r['answer_length']}字 | 总分: {r['total_score']:.1f}分 | 等级: {r['grade']}")
    print(f"   准确性:{r['accuracy']:.0f}/35 | 专业表达:{r['professionalism']:.0f}/25 | 扩展:{r['extension']:.0f}/20 | 完整性:{r['completeness']:.0f}/20")
    print(f"   优点: {'; '.join(r['strengths'])}")
    if r['suggestion'] != '继续保持高质量答疑':
        print(f"   建议: {r['suggestion']}")
    print("-" * 70)
    print()

# 按人员汇总
print("=" * 70)
print("【按人员汇总】")
print()

staff_stats = defaultdict(lambda: {'count': 0, 'total_score': 0, 'grades': [], 'details': []})
for r in results:
    staff = r['staff_name']
    staff_stats[staff]['count'] += 1
    staff_stats[staff]['total_score'] += r['total_score']
    staff_stats[staff]['grades'].append(r['grade'])
    staff_stats[staff]['details'].append({
        'id': r['id'],
        'score': r['total_score'],
        'grade': r['grade'],
        'length': r['answer_length']
    })

print(f"{'姓名':<30} | {'答疑数':<6} | {'平均分':<8} | {'总字数':<8} | {'优秀':<4} | {'良好':<4} | {'合格':<4} | {'需改进':<4}")
print("-" * 90)

for staff, stats in sorted(staff_stats.items(), key=lambda x: x[1]['total_score'], reverse=True):
    avg = stats['total_score'] / stats['count']
    total_len = sum(d['length'] for d in stats['details'])
    grades = stats['grades']
    print(f"{staff:<30} | {stats['count']:<6} | {avg:<8.1f} | {total_len:<8} | {grades.count('优秀'):<4} | {grades.count('良好'):<4} | {grades.count('合格'):<4} | {grades.count('需改进')+grades.count('不合格'):<4}")

# 评估总结
print()
print("=" * 70)
print("【评估总结】")
print()

total_count = len(results)
total_avg = sum(r['total_score'] for r in results) / total_count
total_answers = sum(r['answer_length'] for r in results)
excellent = sum(1 for r in results if r['grade'] == '优秀')
good = sum(1 for r in results if r['grade'] == '良好')
pass_count = sum(1 for r in results if r['grade'] == '合格')
need_improve = sum(1 for r in results if r['grade'] in ['需改进', '不合格'])

print(f"📊 总答疑数: {total_count}条")
print(f"📝 总字数: {total_answers}字 (平均每条 {total_answers//total_count}字)")
print(f"📈 平均得分: {total_avg:.1f}分")
print()
print(f"🏆 优秀率: {excellent/total_count*100:.1f}% ({excellent}条)")
print(f"✅ 良好率: {good/total_count*100:.1f}% ({good}条)")
print(f"⚠️ 合格率: {pass_count/total_count*100:.1f}% ({pass_count}条)")
print(f"📚 需改进: {(need_improve)/total_count*100:.1f}% ({need_improve}条)")
print()

# 保存结果
output = {
    'evaluation_date': datetime.now().strftime("%Y-%m-%d %H:%M"),
    'total_answers': total_count,
    'total_words': total_answers,
    'average_score': round(total_avg, 1),
    'results': results,
    'staff_summary': {
        staff: {
            'count': stats['count'],
            'avg_score': round(stats['total_score'] / stats['count'], 1),
            'total_words': sum(d['length'] for d in stats['details']),
            'grades': stats['grades']
        }
        for staff, stats in staff_stats.items()
    }
}

with open('output/evaluation_results.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print("=" * 70)
print("详细结果已保存到: output/evaluation_results.json")
