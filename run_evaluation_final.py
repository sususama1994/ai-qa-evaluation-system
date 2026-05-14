# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 最终评估版
采用百分制评分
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

def evaluate_final(sender, question, answer):
    """
    评估答疑质量 (百分制)
    评分标准:
    - 准确性 (35分): 答案是否正确、有无依据
    - 专业表达 (25分): 术语准确性、条理性
    - 扩展内容 (20分): 延伸考点、记忆技巧
    - 完整性 (20分): 多角度解答
    """
    accuracy = 0      # 准确性 (0-35)
    professionalism = 0  # 专业表达 (0-25)
    extension = 0     # 扩展内容 (0-20)
    completeness = 0  # 完整性 (0-20)
    
    strengths = []
    suggestions = []
    
    # === 准确性评估 (0-35分) ===
    # 基础分：给出明确答案
    if re.search(r'答案[ABCDE]|[选答][ABCDE]', answer):
        accuracy += 15
    elif re.search(r'正确|错误|选[A-E]|选[A-E]', answer):
        accuracy += 10
    
    # 解释分：原理解释
    reason_keywords = ['因为', '由于', '所以', '依据', '原则', '机制', '是', '指', '为']
    reason_count = sum(1 for kw in reason_keywords if kw in answer)
    if reason_count >= 2:
        accuracy += 15
        strengths.append('原理解释清晰')
    elif reason_count >= 1:
        accuracy += 10
    
    # 计算分：如果是计算题
    if '＝' in answer or ('%' in answer and 'ml' in answer):
        accuracy += 5
        strengths.append('包含计算过程')
    
    # === 专业表达评估 (0-25分) ===
    # 术语分
    medical_terms = ['肺炎', '高血压', '脱水', '感染', '护理', '诊断', '治疗', 
                     '体温', '热型', '病因', '机制', '症状', '体征', '禁忌', 
                     '并发症', '出血', '惊厥', '休克', '水肿', '缺氧', '炎症',
                     '结核', '结石', '疝', '妊娠', '分娩', '儿科', '妇科']
    term_count = sum(1 for term in medical_terms if term in answer)
    
    if term_count >= 3:
        professionalism += 15
        strengths.append('专业术语丰富')
    elif term_count >= 1:
        professionalism += 10
    
    # 条理分
    if '\n' in answer or re.search(r'\d+\.|、|；', answer):
        professionalism += 10
        strengths.append('条理清晰')
    
    # === 扩展内容评估 (0-20分) ===
    # 考试技巧分
    if any(kw in answer for kw in ['考试', '答题', '记忆', '口诀', '技巧', '关键', '注意', '重点']):
        extension += 10
        strengths.append('提供考试技巧')
    
    # 延伸分
    if any(kw in answer for kw in ['相关', '其他', '常见', '区别', '例如', '比如']):
        extension += 5
    
    # 详实分
    if len(answer) > 150:
        extension += 5
        strengths.append('内容详实')
    elif len(answer) > 80:
        extension += 3
    
    # === 完整性评估 (0-20分) ===
    aspects = 0
    if accuracy >= 20:  # 有明确答案
        aspects += 1
    if professionalism >= 15:  # 有专业解释
        aspects += 1
    if extension >= 10:  # 有扩展内容
        aspects += 1
    
    if aspects >= 3:
        completeness = 18
    elif aspects == 2:
        completeness = 14
    else:
        completeness = 10
    
    # 计算总分 (百分制)
    total = accuracy + professionalism + extension + completeness
    
    # 等级评定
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
    if accuracy < 20:
        suggestions.append('建议增加原理解释')
    if professionalism < 15:
        suggestions.append('建议使用更多专业术语')
    if extension < 10:
        suggestions.append('建议提供考试技巧和延伸考点')
    if completeness < 14:
        suggestions.append('建议多角度解答')
    
    return {
        'accuracy': accuracy,
        'professionalism': professionalism,
        'extension': extension,
        'completeness': completeness,
        'total_score': total,
        'grade': grade,
        'strengths': strengths,
        'suggestions': suggestions
    }

# 执行评估
print("=" * 75)
print("兼职答疑AI评估报告 - 阿虎医考群")
print("评估日期:", datetime.now().strftime("%Y-%m-%d %H:%M"))
print("=" * 75)
print()

results = []
for i, item in enumerate(answers):
    result = evaluate_final(item['parttime_name'], item['question'], item['answer'])
    result['id'] = i + 1
    result['staff_name'] = item['parttime_name']
    result['answer_preview'] = item['answer'][:100].replace('\n', ' ')
    result['answer_length'] = len(item['answer'])
    results.append(result)

# 输出详细结果
print("【详细评估结果】")
print()
for r in results:
    print(f"#{r['id']:02d} | {r['staff_name']}")
    print(f"   答案长度: {r['answer_length']}字 | 总分: {r['total_score']}分 | 等级: {r['grade']}")
    print(f"   准确性:{r['accuracy']}/35 | 专业表达:{r['professionalism']}/25 | 扩展:{r['extension']}/20 | 完整性:{r['completeness']}/20")
    if r['strengths']:
        print(f"   亮点: {'; '.join(r['strengths'])}")
    if r['suggestions']:
        print(f"   建议: {'; '.join(r['suggestions'])}")
    print("-" * 75)
    print()

# 按人员汇总
print("=" * 75)
print("【兼职员工绩效排名】")
print()

staff_stats = defaultdict(lambda: {'count': 0, 'total_score': 0, 'grades': [], 'total_words': 0})
for r in results:
    staff = r['staff_name']
    staff_stats[staff]['count'] += 1
    staff_stats[staff]['total_score'] += r['total_score']
    staff_stats[staff]['total_words'] += r['answer_length']
    staff_stats[staff]['grades'].append(r['grade'])

print(f"{'排名':<4} | {'姓名':<28} | {'答疑数':<6} | {'总字数':<6} | {'均分':<6} | {'优秀':<4} | {'良好':<4} | {'合格':<4} | {'需改进':<5}")
print("-" * 95)

rank = 1
for staff, stats in sorted(staff_stats.items(), key=lambda x: x[1]['total_score']/x[1]['count'], reverse=True):
    avg = stats['total_score'] / stats['count']
    grades = stats['grades']
    grade_excellent = grades.count('优秀')
    grade_good = grades.count('良好')
    grade_pass = grades.count('合格')
    grade_need = grades.count('需改进') + grades.count('不合格')
    print(f"{rank:<4} | {staff:<28} | {stats['count']:<6} | {stats['total_words']:<6} | {avg:<6.1f} | {grade_excellent:<4} | {grade_good:<4} | {grade_pass:<4} | {grade_need:<5}")
    rank += 1

# 评估总结
print()
print("=" * 75)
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
print(f"📈 整体平均分: {total_avg:.1f}分")
print()
print(f"🏆 优秀(≥90): {excellent}条 ({excellent/total_count*100:.1f}%)")
print(f"✅ 良好(80-89): {good}条 ({good/total_count*100:.1f}%)")
print(f"⚠️ 合格(70-79): {pass_count}条 ({pass_count/total_count*100:.1f}%)")
print(f"📚 需改进(<70): {need_improve}条 ({need_improve/total_count*100:.1f}%)")
print()

# 综合评价
if total_avg >= 85:
    print("【综合评价】整体表现优秀，兼职员工答疑质量高，值得肯定。")
elif total_avg >= 75:
    print("【综合评价】整体表现良好，建议继续提升扩展内容方面的质量。")
elif total_avg >= 65:
    print("【综合评价】整体表现合格，建议增加原理解释和考试技巧。")
else:
    print("【综合评价】整体表现需改进，建议加强专业知识学习和答题规范。")

# 保存结果
output = {
    'evaluation_date': datetime.now().strftime("%Y-%m-%d %H:%M"),
    'total_answers': total_count,
    'total_words': total_answers,
    'average_score': round(total_avg, 1),
    'grade_distribution': {
        'excellent': excellent,
        'good': good,
        'pass': pass_count,
        'need_improve': need_improve
    },
    'results': results,
    'staff_summary': {
        staff: {
            'count': stats['count'],
            'avg_score': round(stats['total_score'] / stats['count'], 1),
            'total_words': stats['total_words'],
            'grades': stats['grades']
        }
        for staff, stats in staff_stats.items()
    }
}

with open('output/evaluation_results.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print()
print("=" * 75)
print("详细结果已保存到: output/evaluation_results.json")
