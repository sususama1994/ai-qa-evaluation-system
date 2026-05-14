#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将工单数据转换为评估系统可用的问答对格式
"""

import pandas as pd
import json
import os
from datetime import datetime

INPUT_FILE = r'c:\Users\Administrator\Desktop\兼职答疑AI评估系统_20260511_154928\data\答疑AI分析-工单筛选数据.xlsx'
OUTPUT_QA_JSON = 'output/qa_pairs_ticket.json'
OUTPUT_CHAT_CSV = 'data/聊天记录_工单转换.csv'
OUTPUT_ROSTER_CSV = 'data/成员名单_工单转换.csv'


def convert_to_qa_pairs(df):
    """将工单数据转换为问答对格式"""
    qa_pairs = []
    
    for _, row in df.iterrows():
        question_content = str(row.get('que_text', '')).strip()
        answer_content = str(row.get('reply_content', '')).strip()
        
        if not question_content or not answer_content:
            continue
        
        # 构建完整题目（包含共用题干）
        full_question = question_content
        common_stem = str(row.get('共用题干', '')).strip()
        if common_stem:
            full_question = common_stem + ' ' + question_content
        
        # 获取选项信息
        options = str(row.get('选项及答案', '')).strip()
        
        qa_pair = {
            'qa_id': f"q_{row.get('ticket_number', '')}_{row.get('id', '')}",
            'question_content': full_question,
            'answer_content': answer_content,
            'subject': row.get('科目', 'general'),
            'question_type': row.get('题型', ''),
            'correct_answer': str(row.get('正确选项', '')).strip(),
            'options': options,
            'ticket_number': row.get('ticket_number', ''),
            'create_time': str(row.get('create_time', '')),
            'question_id': row.get('question_id', ''),
            'group_id': row.get('group_id', ''),
            'source': row.get('来源', ''),
            'category': row.get('题目分类', ''),
            'full_question': full_question,
            'full_answer': answer_content
        }
        qa_pairs.append(qa_pair)
    
    return qa_pairs


def convert_to_chat_format(df):
    """转换为聊天记录CSV格式"""
    chat_records = []
    
    for _, row in df.iterrows():
        # 提问（模拟督学提问）
        chat_records.append({
            '发送者': '督学老师',
            '内容': str(row.get('que_text', '')).strip(),
            '时间': str(row.get('create_time', ''))
        })
        
        # 回答（模拟兼职老师回答）
        chat_records.append({
            '发送者': 'AI答疑助手',
            '内容': str(row.get('reply_content', '')).strip(),
            '时间': str(row.get('create_time', ''))
        })
    
    return pd.DataFrame(chat_records)


def create_roster():
    """创建成员名单"""
    return pd.DataFrame([
        {'姓名': '督学老师', '是否员工': '是', '所属科目': '综合'},
        {'姓名': 'AI答疑助手', '是否员工': '否', '所属科目': '综合'}
    ])


def main():
    print('='*60)
    print('工单数据转换工具')
    print('='*60)
    
    # 加载工单数据
    print('[OK] 加载工单数据...')
    df = pd.read_excel(INPUT_FILE)
    print(f'[OK] 加载完成，共 {len(df)} 条记录')
    
    # 转换为问答对格式
    print('[OK] 转换为问答对格式...')
    qa_pairs = convert_to_qa_pairs(df)
    os.makedirs('output', exist_ok=True)
    with open(OUTPUT_QA_JSON, 'w', encoding='utf-8') as f:
        json.dump(qa_pairs, f, ensure_ascii=False, indent=2)
    print(f'[OK] 问答对已保存: {OUTPUT_QA_JSON}')
    
    # 转换为聊天记录格式
    print('[OK] 转换为聊天记录格式...')
    chat_df = convert_to_chat_format(df)
    chat_df.to_csv(OUTPUT_CHAT_CSV, index=False, encoding='utf-8-sig')
    print(f'[OK] 聊天记录已保存: {OUTPUT_CHAT_CSV}')
    
    # 创建成员名单
    print('[OK] 创建成员名单...')
    roster_df = create_roster()
    roster_df.to_csv(OUTPUT_ROSTER_CSV, index=False, encoding='utf-8-sig')
    print(f'[OK] 成员名单已保存: {OUTPUT_ROSTER_CSV}')
    
    # 统计信息
    print(f'\\n统计信息:')
    print(f'原始工单: {len(df)} 条')
    print(f'有效问答对: {len(qa_pairs)} 条')
    print(f'科目分布:')
    subject_counts = df['科目'].value_counts()
    for subject, count in subject_counts.items():
        print(f'  - {subject}: {count} 条')
    
    return qa_pairs


if __name__ == '__main__':
    main()
