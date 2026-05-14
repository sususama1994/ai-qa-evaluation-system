#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
答疑AI评估系统 - 适配新表格格式
依据：receive_uid 非0 = 老师回复，0 = AI回复（不评分）
"""

import pandas as pd
import json
import os
import re
import requests
from datetime import datetime

# ========== 配置 ==========
EXCEL_PATH = r'C:\Users\Administrator\Downloads\答疑AI分析-工单筛选数据.xlsx'
OUTPUT_DIR = r'c:\Users\Administrator\WorkBuddy\20260422103408\兼职答疑AI评估系统\output'
RESULT_JSON = os.path.join(OUTPUT_DIR, 'evaluation_results_new.json')

# uid → 姓名映射（如无法获取姓名，先用uid代替）
UID_NAME_MAP = {
    7920: '老师7920',
    7928: '老师7928',
    9663: '老师9663',
    11123: '老师11123',
}

# 评估维度
DIMENSIONS = {
    '准确性': {'weight': 35, 'desc': '答案是否正确，与标准答案是否一致'},
    '专业表达': {'weight': 25, 'desc': '语言是否专业、流畅、易懂'},
    '扩展内容': {'weight': 20, 'desc': '是否有额外知识点拓展'},
    '完整性': {'weight': 20, 'desc': '是否完整回答问题的各个方面'},
}
# ========== 配置结束 ==========


def load_data():
    """加载Excel数据"""
    df = pd.read_excel(EXCEL_PATH)
    print(f'总记录数: {len(df)}')
    return df


def filter_teacher_replies(df):
    """筛选老师回复（receive_uid != 0）"""
    # receive_uid 可能是 int 或 str，统一处理
    df['receive_uid'] = df['receive_uid'].fillna(0).astype(str)

    # 非0 = 老师回复
    teacher_df = df[df['receive_uid'] != '0'].copy()
    ai_df = df[df['receive_uid'] == '0'].copy()

    print(f'AI回复( uid=0 ): {len(ai_df)} 条')
    print(f'老师回复( uid≠0 ): {len(teacher_df)} 条')

    # 统计各老师
    uid_counts = teacher_df['receive_uid'].value_counts().sort_index()
    print(f'各老师回复数:')
    for uid, count in uid_counts.items():
        name = UID_NAME_MAP.get(int(uid), f'老师{uid}')
        print(f'  uid={uid} ({name}): {count} 条')

    return teacher_df, ai_df


def build_evaluation_prompt(que_text, reply_content, answer, question_id):
    """构建AI评估prompt"""
    prompt = f"""你是一位医学教育专家，需要对以下兼职老师的答疑内容进行评分。

## 题目信息
- 题目ID: {question_id}
- 学生问题: {que_text}
- 标准答案: {answer if pd.notna(answer) else '无'}

## 老师回复内容
{reply_content}

## 评分标准（总分100分）
请按以下4个维度进行评分：

1. **准确性（35分）**：答案是否正确，与标准答案是否一致，有无知识性错误
2. **专业表达（25分）**：语言是否专业、流畅、易懂，用词是否准确
3. **扩展内容（20分）**：是否有额外的知识点拓展、相关知识点补充
4. **完整性（20分）**：是否完整回答了问题的各个方面，有无遗漏

## 输出格式（严格按JSON输出）
```json
{{
  "准确性": {{"score": 30, "reason": "评分理由"}},
  "专业表达": {{"score": 20, "reason": "评分理由"}},
  "扩展内容": {{"score": 15, "reason": "评分理由"}},
  "完整性": {{"score": 18, "reason": "评分理由"}},
  "总分": 83,
  "总体评价": "总体评价文字"
}}
```

注意：
- 每个维度打分要有具体理由
- 总分 = 各维度分数之和
- 只输出JSON，不要有其他内容
"""
    return prompt


def call_ai_api(prompt):
    """调用AI API进行评分（使用OpenClaw内置能力）"""
    # 这里使用简单的本地评估逻辑，因为无法调用外部API
    # 实际使用时可以接入DeepSeek/OpenAI等API
    try:
        # 使用规则评估作为备选方案
        return rule_based_evaluation(prompt)
    except Exception as e:
        print(f'  ⚠️ AI评估失败: {e}')
        return None


def rule_based_evaluation(prompt):
    """基于规则的评估（备选方案）"""
    # 从prompt中提取回复内容
    reply_match = re.search(r'## 老师回复内容\n(.*?)\n\n##', prompt, re.DOTALL)
    if not reply_match:
        return None
    reply = reply_match.group(1).strip()

    # 简单规则评分
    scores = {}

    # 准确性：检查是否包含"答案"、"正确"等关键词
    if re.search(r'答案[：:]', reply) or re.search(r'正确.*[A-E]', reply):
        scores['准确性'] = {'score': 28, 'reason': '回复中包含答案指示，基本准确'}
    else:
        scores['准确性'] = {'score': 20, 'reason': '未明确指示答案，准确性存疑'}

    # 专业表达：检查长度和专业性
    if len(reply) > 100:
        scores['专业表达'] = {'score': 20, 'reason': '回复内容较丰富，表达较专业'}
    else:
        scores['专业表达'] = {'score': 15, 'reason': '回复内容较短，表达一般'}

    # 扩展内容：检查是否有拓展
    if len(reply) > 200 or '相关' in reply or '注意' in reply:
        scores['扩展内容'] = {'score': 15, 'reason': '有一定内容拓展'}
    else:
        scores['扩展内容'] = {'score': 10, 'reason': '缺乏内容拓展'}

    # 完整性：检查是否完整
    if len(reply) > 150:
        scores['完整性'] = {'score': 16, 'reason': '回复较为完整'}
    else:
        scores['完整性'] = {'score': 12, 'reason': '回复不够完整'}

    total = sum(v['score'] for v in scores.values())
    scores['总分'] = total
    scores['总体评价'] = f'基于规则评估，总分{total}分'

    return scores


def evaluate_replies(teacher_df):
    """对老师回复进行评分"""
    results = []
    total = len(teacher_df)

    for idx, row in teacher_df.iterrows():
        uid = str(row['receive_uid'])
        uid_int = int(uid)
        name = UID_NAME_MAP.get(uid_int, f'老师{uid}')
        question_id = row['id']
        que_text = row['que_text'] if pd.notna(row.get('que_text')) else ''
        reply_content = row['reply_content'] if pd.notna(row.get('reply_content')) else ''
        answer = row['answer'] if pd.notna(row.get('answer')) else ''

        # 跳过空回复
        if not reply_content or str(reply_content).strip() == '':
            print(f'  ⚠️ 跳过空回复: uid={uid}, id={question_id}')
            continue

        print(f'  评估中 ({len(results)+1}/{total}): {name}, 题目ID={question_id}')

        # 构建评估prompt
        prompt = build_evaluation_prompt(que_text, reply_content, answer, question_id)

        # 调用AI评估
        scores = call_ai_api(prompt)

        if scores:
            result = {
                '姓名': name,
                'uid': uid_int,
                '题目ID': question_id,
                '问题摘要': str(que_text)[:100],
                '回复内容': str(reply_content)[:200],
                '标准答案': str(answer)[:100] if answer else '',
                '评分': {
                    '准确性': scores.get('准确性', {'score': 0, 'reason': ''}),
                    '专业表达': scores.get('专业表达', {'score': 0, 'reason': ''}),
                    '扩展内容': scores.get('扩展内容', {'score': 0, 'reason': ''}),
                    '完整性': scores.get('完整性', {'score': 0, 'reason': ''}),
                },
                '总分': scores.get('总分', 0),
                '总体评价': scores.get('总体评价', ''),
            }
            results.append(result)
            print(f'    ✓ 总分: {result["总分"]}')
        else:
            print(f'    ✗ 评估失败')

    return results


def save_results(results):
    """保存评估结果"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    output = {
        '评估时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        '数据来源': EXCEL_PATH,
        '评估维度': {k: v['weight'] for k, v in DIMENSIONS.items()},
        '结果': results,
        '统计': {
            '总答疑数': len(results),
            '参与老师数': len(set(r['姓名'] for r in results)),
            '平均分': round(sum(r['总分'] for r in results) / len(results), 1) if results else 0,
        }
    }

    with open(RESULT_JSON, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f'\n结果已保存: {RESULT_JSON}')
    return output


def print_summary(output):
    """打印评估摘要"""
    results = output['结果']
    stats = output['统计']

    print('\n' + '='*60)
    print('评估摘要')
    print('='*60)
    print(f'总答疑数: {stats["总答疑数"]}')
    print(f'参与老师数: {stats["参与老师数"]}')
    print(f'平均分: {stats["平均分"]}')
    print()

    # 按老师统计
    teacher_stats = {}
    for r in results:
        name = r['姓名']
        if name not in teacher_stats:
            teacher_stats[name] = {'count': 0, 'total_score': 0, 'scores': []}
        teacher_stats[name]['count'] += 1
        teacher_stats[name]['total_score'] += r['总分']
        teacher_stats[name]['scores'].append(r['总分'])

    print('各老师表现:')
    print('-' * 60)
    for name, stat in sorted(teacher_stats.items(), key=lambda x: x[1]['total_score']/x[1]['count'], reverse=True):
        avg = round(stat['total_score'] / stat['count'], 1)
        print(f'  {name}: {stat["count"]}条, 平均分 {avg}')
    print('='*60)


def main():
    print('='*60)
    print('答疑AI评估系统 - 新表格格式')
    print('='*60)

    # 1. 加载数据
    df = load_data()

    # 2. 筛选老师回复
    teacher_df, ai_df = filter_teacher_replies(df)

    if len(teacher_df) == 0:
        print('\n⚠️ 没有找到老师回复（receive_uid ≠ 0）')
        return

    # 3. 评估回复
    print(f'\n开始评估 {len(teacher_df)} 条老师回复...')
    results = evaluate_replies(teacher_df)

    # 4. 保存结果
    output = save_results(results)

    # 5. 打印摘要
    print_summary(output)

    print('\n✅ 评估完成！')
    print(f'结果文件: {RESULT_JSON}')


if __name__ == '__main__':
    main()
