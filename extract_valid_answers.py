# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 提取有效答疑记录
身份判定逻辑（按用户要求）：
    【是否员工】= "是" → 督学（员工）→ 代表学员提问，不需要打分
    【是否员工】= "否" → 兼职老师 → 需要被打分识别
"""
import pandas as pd
import json
import re
import sys
sys.stdout.reconfigure(encoding='utf-8')

df = pd.read_excel('C:/Users/Administrator/Downloads/客户群聊天记录2026-04-15(1)(1).xlsx')

# 排除的简短回复
exclude_patterns = ['稍等', '好的', '嗯', '谢谢', '知道了', '收到']

# 需要分析的兼职老师有效答疑
effective_answers = []

# 用于去重：{(问题摘要, 兼职老师真实姓名): 已有答疑}
seen_answers = {}

def extract_parttime_name(sender: str) -> str:
    """从发送者名称中提取兼职老师真实姓名
    
    按格式: 兼职+姓名+【科室】
    例如：兼职+朱莉【泌尿外科】 → 朱莉
          兼职+赵云洋+【临床科】 → 赵云洋
          兼职+李丹丹+【全科】 → 李丹丹
    """
    # 移除前缀
    name = re.sub(r'^兼职\s*[-+]\s*', '', sender)
    
    # 检查是否有【】包裹的科室标注
    dept_match = re.search(r'【([^】]+)】', name)
    if dept_match:
        # 提取【】前面的内容（可能带+号）
        before_dept = name[:dept_match.start()].strip()
        # 去掉末尾可能存在的+号
        before_dept = before_dept.rstrip('+').strip()
        return before_dept
    
    # 不符合格式，返回空（不识别）
    return ''

# 遍历找问答对
i = 0
while i < len(df):
    row = df.iloc[i]
    sender = str(row.get('发送人', ''))
    content = str(row.get('消息内容', '')) if pd.notna(row.get('消息内容')) else ''
    is_employee = str(row.get('是否员工', '')) == '是'
    
    # 【核心判定】是否员工 = 否 → 兼职老师 → 需要评分
    is_parttime = not is_employee and pd.notna(row.get('是否员工'))
    
    is_valid_answer = content and len(content) > 20 and not any(p in content for p in exclude_patterns)
    is_not_image_only = 'DISPIMG' not in content or len(content) > 50
    
    if is_parttime and is_valid_answer and is_not_image_only:
        # 提取兼职老师真实姓名（必须符合 兼职+姓名+【科室】 格式）
        parttime_name = extract_parttime_name(sender)
        
        # 跳过无法识别的格式
        if not parttime_name:
            i += 1
            continue
        
        # 找前面的提问（督学发的）
        question = ''
        question_key = ''
        for j in range(max(0, i-5), i):
            prev_row = df.iloc[j]
            prev_sender = str(prev_row.get('发送人', ''))
            prev_content = str(prev_row.get('消息内容', '')) if pd.notna(prev_row.get('消息内容')) else ''
            prev_is_employee = str(prev_row.get('是否员工', '')) == '是'
            
            # 督学提问 = 员工身份 + 提问特征
            if prev_is_employee:
                if '?' in prev_content or '？' in prev_content or '帮我' in prev_content or '请问' in prev_content or '学员问' in prev_content:
                    question = prev_content[:200]
                    question_key = re.sub(r'\s+', ' ', prev_content[:100]).lower()
                    break
        
        # 如果没找到提问，看看是否回复了督学发的图片题目
        if not question and i > 0:
            for j in range(max(0, i-3), i):
                prev_row = df.iloc[j]
                prev_sender = str(prev_row.get('发送人', ''))
                prev_content = str(prev_row.get('消息内容', '')) if pd.notna(prev_row.get('消息内容')) else ''
                if '阿虎' in prev_sender and 'DISPIMG' in prev_content:
                    question = '[Teacher posted question image]'
                    question_key = 'image_question'
                    break
        
        # ========== 同内容去重 ==========
        if question_key and parttime_name:
            dedup_key = (question_key, parttime_name)
            if dedup_key in seen_answers:
                existing = seen_answers[dedup_key]
                existing_norm = re.sub(r'\s+', ' ', existing[:500]).lower()
                new_norm = re.sub(r'\s+', ' ', content[:500]).lower()
                if existing_norm in new_norm or len(existing_norm) / max(len(new_norm), 1) > 0.85:
                    i += 1
                    continue
        
        # 提取图片ID
        img_ids = re.findall(r'"(ID_[A-F0-9]+)"', content)
        
        # 清理内容中的图片引用
        clean_content = re.sub(r'=DISPIMG\([^)]+\)', '', content).strip()
        
        effective_answers.append({
            'index': len(effective_answers) + 1,
            'parttime_name': parttime_name,     # 兼职老师真实姓名
            'raw_sender': sender,                # 原始发送者
            'identity': '兼职老师',              # 身份标签
            'answer': clean_content[:800],
            'question': question[:200] if question else '[No question found]',
            'images': img_ids
        })
        
        # 记录用于去重
        if question_key and parttime_name:
            seen_answers[(question_key, parttime_name)] = clean_content
    
    i += 1

# 输出统计
print(f'Found {len(effective_answers)} valid Q&A pairs from part-time teachers')
print()

# 按人名分组统计
from collections import Counter
staff_counts = Counter(item['parttime_name'] for item in effective_answers)
print('=== Stats by Part-time Teacher ===')
for name, count in staff_counts.most_common():
    print(f'  {name}: {count} answers')

# 保存为JSON
with open('output/effective_answers.json', 'w', encoding='utf-8') as f:
    json.dump(effective_answers, f, ensure_ascii=False, indent=2)
print()
print('Saved to output/effective_answers.json')
