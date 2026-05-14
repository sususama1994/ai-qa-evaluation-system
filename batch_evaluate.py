# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 批量评估脚本
评估兼职员工的答疑回复质量
"""
import json
import sys
import os
from datetime import datetime
sys.stdout.reconfigure(encoding='utf-8')

# 读取有效答疑记录
with open('output/effective_answers.json', 'r', encoding='utf-8') as f:
    answers = json.load(f)

print(f"待评估答疑数量: {len(answers)}")
print()

# 评估Prompt模板
EVALUATION_PROMPT = """你是护理学/医学考试答疑的质量评估专家。请对以下兼职员工的答疑回复进行评估。

## 评估维度（满分100分）

### 1. 准确性 (35分)
- 答案是否正确
- 知识点是否准确
- 是否有错误或误导性内容

### 2. 专业表达 (25分)
- 语言是否规范
- 条理是否清晰
- 是否使用正确的医学术语

### 3. 扩展内容 (20分)
- 是否提供相关考点延伸
- 是否有记忆口诀或技巧
- 是否关联其他知识点

### 4. 完整性 (20分)
- 是否完整回答问题
- 是否覆盖所有选项/要点

## 答题者: {sender}

## 问题: {question}

## 回复内容:
{answer}

## 评估要求:
1. 仔细阅读回复内容，判断其质量
2. 给出每项的具体评分(0-100)
3. 给出总评和主要优点/不足
4. 只输出JSON格式，不要其他内容

## 输出格式:
{{
    "accuracy": <0-100的数值>,
    "professionalism": <0-100的数值>,
    "extension": <0-100的数值>,
    "completeness": <0-100的数值>,
    "total_score": <加权总分>,
    "grade": "优秀/良好/合格/需改进",
    "strengths": ["优点1", "优点2"],
    "weaknesses": ["不足1", "不足2"],
    "suggestion": "改进建议"
}}
"""

def evaluate_answer(sender, question, answer):
    """调用AI评估单条答疑"""
    prompt = EVALUATION_PROMPT.format(
        sender=sender,
        question=question,
        answer=answer
    )
    return prompt

# 生成评估任务
evaluation_tasks = []
for i, item in enumerate(answers):
    task = {
        'id': i + 1,
        'staff_name': item['sender'],
        'question': item['question'],
        'answer': item['answer'],
        'prompt': evaluate_answer(item['sender'], item['question'], item['answer'])
    }
    evaluation_tasks.append(task)

# 保存评估任务
with open('output/evaluation_tasks.json', 'w', encoding='utf-8') as f:
    json.dump(evaluation_tasks, f, ensure_ascii=False, indent=2)

print("评估任务已生成，请使用AI模型进行评估")
print("保存位置: output/evaluation_tasks.json")
print()
print("=" * 60)
print("评估任务预览:")
for i, task in enumerate(evaluation_tasks[:3]):
    print(f"\n任务 {i+1}: {task['staff_name']}")
    print(f"问题: {task['question'][:50]}...")
    print(f"回复: {task['answer'][:80]}...")
