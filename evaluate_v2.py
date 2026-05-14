#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
答疑AI评估系统 V2 - 适配新评分提示词
评分规则：满分10分，4档（10/8/6/0），3种场景分类
"""

import pandas as pd
import json
import os
import re
from datetime import datetime

# ========== 配置 ==========
EXCEL_PATH = r'C:\Users\Administrator\Downloads\答疑AI分析-工单筛选数据.xlsx'
OUTPUT_DIR = r'c:\Users\Administrator\WorkBuddy\20260422103408\兼职答疑AI评估系统\output'
RESULT_JSON = os.path.join(OUTPUT_DIR, 'evaluation_results_v2.json')

# uid → 姓名映射
UID_NAME_MAP = {
    7920: '老师7920',
    7928: '老师7928',
    9663: '老师9663',
    11123: '老师11123',
}

# 评分档位
SCORE_RULES = {
    10: '优秀',
    8: '良好',
    6: '合格',
    0: '不合格',
}
# ========== 配置结束 ==========


def load_data():
    """加载Excel数据"""
    df = pd.read_excel(EXCEL_PATH)
    print(f'总记录数: {len(df)}')
    return df


def filter_teacher_replies(df):
    """筛选老师回复（receive_uid != 0）"""
    df['receive_uid'] = df['receive_uid'].fillna(0).astype(str)
    teacher_df = df[df['receive_uid'] != '0'].copy()

    print(f'老师回复( uid≠0 ): {len(teacher_df)} 条')

    uid_counts = teacher_df['receive_uid'].value_counts().sort_index()
    for uid, count in uid_counts.items():
        name = UID_NAME_MAP.get(int(uid), f'老师{uid}')
        print(f'  uid={uid} ({name}): {count} 条')

    return teacher_df


def detect_scenario(row):
    """识别场景类型"""
    fj = str(row.get('附件信息', '[]'))
    que_text = str(row.get('que_text', '')).strip()
    options = str(row.get('选项及答案', '')).strip()
    subject = str(row.get('科目', '')).strip()

    has_image = fj.startswith('["https://')

    if not has_image:
        return 1  # 场景1：无附件
    elif has_image and (que_text or options or subject):
        return 2  # 场景2：有图+有字段
    else:
        return 3  # 场景3：有图+无字段


def clean_answer(val):
    """清洗答案值，去掉方括号等"""
    if pd.isna(val):
        return ''
    s = str(val).strip()
    # 去掉首尾方括号/圆括号
    if s.startswith('[') and s.endswith(']'):
        s = s[1:-1]
    if s.startswith('(') and s.endswith(')'):
        s = s[1:-1]
    return s.upper()


def restore_question(row, scenario):
    """还原完整题目"""
    que_text = row.get('que_text', '') if pd.notna(row.get('que_text')) else ''
    options = row.get('选项及答案', '') if pd.notna(row.get('选项及答案')) else ''
    answer = clean_answer(row.get('answer', ''))
    correct = clean_answer(row.get('正确选项', ''))
    subject = row.get('科目', '') if pd.notna(row.get('科目')) else ''
    q_type = row.get('题型', '') if pd.notna(row.get('题型')) else ''
    desc = row.get('description', '') if pd.notna(row.get('description')) else ''
    fj = row.get('附件信息', '') if pd.notna(row.get('附件信息')) else ''

    # 题目还原
    question_parts = []
    if subject:
        question_parts.append(f'科目：{subject}')
    if q_type:
        question_parts.append(f'题型：{q_type}')
    if desc and desc != '无':
        question_parts.append(f'问题描述：{desc}')
    if que_text:
        question_parts.append(f'题干：{que_text}')
    if options:
        question_parts.append(f'选项及答案：{options}')
    if correct:
        question_parts.append(f'标准答案：{correct}')

    question = '；'.join(question_parts) if question_parts else '（无法从表格字段还原，需图片识别）'

    # 参考解答
    ref_answer = ''
    if correct:
        ref_answer = f'正确选项：{correct}'
    if options and answer:
        # 从选项中提取答案
        try:
            opts = eval(options) if options.startswith('{') else {}
            if str(answer) in opts:
                ref_answer = f'正确选项：{answer}（{opts.get(str(answer), "")}）'
        except:
            pass

    return question, ref_answer, fj


def parse_options(options_str):
    """解析选项字符串 {A:xxx,B:yyy,...}"""
    try:
        if options_str.startswith('{'):
            opts = eval(options_str)
            return opts if isinstance(opts, dict) else {}
    except:
        pass
    return {}


def extract_answer_from_reply(reply_content, options_dict, correct_answer):
    """从回复中提取答案（支持多种格式）"""
    reply = str(reply_content)

    # 多种答案格式匹配
    patterns = [
        r'答案[：:选]\s*([A-Ea-e])',
        r'正确答案是?\s*([A-Ea-e])',
        r'选([A-Ea-e])\s*[，,。、]',
        r'\b([A-Ea-e])\s*选项[是为对]',
        r'^\s*([A-Ea-e])[.。\s]',
    ]

    for pattern in patterns:
        match = re.search(pattern, reply)
        if match:
            return match.group(1).upper()

    # 从选项内容反推
    for opt, text in options_dict.items():
        if text in reply and len(text) > 2:
            return opt.upper()

    return None


def rule_based_scoring(reply_content, options_str, correct_answer, scenario):
    """
    基于规则的评分（满分10分，4档）
    """
    reply = str(reply_content).strip()
    options = parse_options(options_str)
    # 清洗答案
    correct = clean_answer(correct_answer)

    if not reply or reply == 'nan':
        return 0, '不合格：回复为空或无有效信息'

    # 提取回复中的答案
    extracted_answer = extract_answer_from_reply(reply, options, correct_answer)
    correct = str(correct_answer).strip().upper() if correct_answer else ''

    # 清洗后再比较
    correct = clean_answer(correct_answer)
    if not correct:
        correct = correct_answer if pd.notna(correct_answer) else ''

    # 判断答案是否正确
    answer_correct = False
    if extracted_answer and correct:
        # 处理多选题（如ABE）
        if len(correct) > 1:
            # 多选题：检查每个字母
            answer_correct = all(c in reply.upper() or c in reply_content for c in correct.upper())
        else:
            answer_correct = extracted_answer == correct

    # 检查是否有专业性/逻辑性问题
    reply_len = len(reply)
    has_professional = any(kw in reply for kw in ['患者', '治疗', '护理', '诊断', '药物', '机制', '原因', '方法', '方案'])
    has_wrong = any(kw in reply for kw in ['错误', '不对', '不正确', '虚假', '胡编'])  # 负面词，可能说明在纠错

    # 评分逻辑
    if answer_correct and reply_len > 80 and has_professional:
        # 10分：答案正确 + 有拓展 + 专业
        score = 10
        reason = f'优秀：答案正确（{extracted_answer}={correct}），内容专业详尽，有考点延伸'
    elif answer_correct and (reply_len > 40 or has_professional):
        # 8分：答案正确，但内容不够丰富
        score = 8
        if reply_len <= 40:
            reason = f'良好：答案正确（{extracted_answer}={correct}），但回复较短，内容不够完整'
        else:
            reason = f'良好：答案正确（{extracted_answer}={correct}），但缺少关键考点拓展或表述不够清晰'
    elif answer_correct:
        # 6分：仅解答了问题，答案正确
        score = 6
        reason = f'合格：答案正确（{extracted_answer}={correct}），但内容简略，仅解答了基本问题'
    else:
        # 0分：答案错误或答非所问
        if extracted_answer:
            reason = f'不合格：答案不符（回复指向{extracted_answer}，标准答案为{correct}）'
        else:
            reason = '不合格：未明确给出答案，或答非所问'
        score = 0

    return score, reason


def evaluate_replies(teacher_df):
    """对老师回复进行评分"""
    results = []
    total = len(teacher_df)

    for idx, row in teacher_df.iterrows():
        uid = str(row['receive_uid'])
        uid_int = int(uid)
        name = UID_NAME_MAP.get(uid_int, f'老师{uid}')
        ticket_id = row.get('id', '')
        reply_content = row.get('reply_content', '') if pd.notna(row.get('reply_content')) else ''
        que_text = row.get('que_text', '') if pd.notna(row.get('que_text')) else ''
        options = row.get('选项及答案', '') if pd.notna(row.get('选项及答案')) else ''
        correct = clean_answer(row.get('answer', '')) or clean_answer(row.get('正确选项', ''))

        # 跳过空回复
        if not reply_content or str(reply_content).strip() == '':
            print(f'  ⚠️ 跳过空回复: uid={uid}, id={ticket_id}')
            continue

        print(f'  评估中 ({len(results)+1}/{total}): {name}, ID={ticket_id}')

        # 识别场景
        scenario = detect_scenario(row)

        # 还原题目
        question, ref_answer, fj = restore_question(row, scenario)

        # 评分
        score, reason = rule_based_scoring(reply_content, options, clean_answer(correct), scenario)

        result = {
            'receive_uid': uid_int,
            '姓名': name,
            '题目ID': ticket_id,
            '场景类型': f'场景{scenario}',
            '还原题目': question[:200],
            '参考标准解答': ref_answer[:100] if ref_answer else '需根据专业知识库判定',
            '老师回复内容': str(reply_content)[:300],
            '评分': score,
            '评分理由': reason,
            '档位': SCORE_RULES.get(score, '未知'),
        }
        results.append(result)
        print(f'    ✓ 场景{scenario} | {score}分（{SCORE_RULES.get(score)}）')

    return results


def calculate_stats(results):
    """计算统计数据"""
    # 各老师统计
    teacher_stats = {}
    for r in results:
        name = r['姓名']
        uid = r['receive_uid']
        if uid not in teacher_stats:
            teacher_stats[uid] = {
                '姓名': name,
                'count': 0,
                'scores': [],
            }
        teacher_stats[uid]['count'] += 1
        teacher_stats[uid]['scores'].append(r['评分'])

    # 计算均分、最高、最低
    stats_list = []
    for uid, stat in teacher_stats.items():
        scores = stat['scores']
        avg = round(sum(scores) / len(scores), 1)
        stats_list.append({
            'receive_uid': uid,
            '姓名': stat['姓名'],
            '答疑数': stat['count'],
            '平均分': avg,
            '最高分': max(scores),
            '最低分': min(scores),
            '各档分布': {
                '优秀(10分)': scores.count(10),
                '良好(8分)': scores.count(8),
                '合格(6分)': scores.count(6),
                '不合格(0分)': scores.count(0),
            }
        })

    # 按均分排序
    stats_list.sort(key=lambda x: x['平均分'], reverse=True)

    # 总体统计
    all_scores = [r['评分'] for r in results]
    return {
        '老师统计': stats_list,
        '总体': {
            '总答疑数': len(results),
            '参与老师数': len(teacher_stats),
            '平均分': round(sum(all_scores) / len(all_scores), 1) if all_scores else 0,
            '优秀率': f'{round(all_scores.count(10) / len(all_scores) * 100, 1)}%' if all_scores else '0%',
            '合格率': f'{round((all_scores.count(10)+all_scores.count(8)+all_scores.count(6)) / len(all_scores) * 100, 1)}%' if all_scores else '0%',
        }
    }


def save_results(results, stats):
    """保存评估结果"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    output = {
        '评估时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        '数据来源': EXCEL_PATH,
        '评分规则': '满分10分，4档：10分优秀/8分良好/6分合格/0分不合格',
        '评估场景说明': {
            '场景1': '无附件，用表格字段（que_text/选项及答案/正确选项）还原题目',
            '场景2': '有图片链接+有表格字段，结合图片信息还原',
            '场景3': '有图片链接+无表格字段，需识别图片内容',
        },
        '评分明细': results,
        '统计': stats,
    }

    with open(RESULT_JSON, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f'\n结果已保存: {RESULT_JSON}')
    return output


def print_summary(output):
    """打印评估摘要"""
    stats = output['统计']

    print('\n' + '='*60)
    print('📊 评估摘要（V2版 - 满分10分）')
    print('='*60)

    print(f'\n【总体统计】')
    print(f"  总答疑数: {stats['总体']['总答疑数']}")
    print(f"  参与老师: {stats['总体']['参与老师数']}")
    print(f"  平均分: {stats['总体']['平均分']}")
    print(f"  优秀率: {stats['总体']['优秀率']}")
    print(f"  合格率: {stats['总体']['合格率']}")

    print(f'\n【各老师排名】')
    print('-' * 60)
    for rank, s in enumerate(stats['老师统计'], 1):
        dist = s['各档分布']
        print(f"  #{rank} {s['姓名']}(uid={s['receive_uid']}): 均分{s['平均分']} | {s['答疑数']}条 | "
              f"优{dist['优秀(10分)']}/良{dist['良好(8分)']}/合{dist['合格(6分)']}/不及格{dist['不合格(0分)']}")
    print('='*60)


def main():
    print('='*60)
    print('答疑AI评估系统 V2 - 新评分提示词适配版')
    print('='*60)

    # 1. 加载数据
    df = load_data()

    # 2. 筛选老师回复
    teacher_df = filter_teacher_replies(df)

    if len(teacher_df) == 0:
        print('\n⚠️ 没有找到老师回复')
        return

    # 3. 评估回复
    print(f'\n开始评估 {len(teacher_df)} 条老师回复...')
    results = evaluate_replies(teacher_df)

    # 4. 计算统计
    stats = calculate_stats(results)

    # 5. 保存结果
    output = save_results(results, stats)

    # 6. 打印摘要
    print_summary(output)

    print('\n✅ 评估完成！')


if __name__ == '__main__':
    main()
