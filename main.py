# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 主程序入口
使用方法：
    python main.py --chat 聊天记录.csv --roster 成员名单.xlsx --output output/
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# 添加modules目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'modules'))

from preprocess import ChatPreprocessor
from image_handler import ImageHandler
from evaluator import AnswerEvaluator
from reporter import PerformanceReporter


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='兼职答疑AI评估系统')
    parser.add_argument('--chat', required=True, help='聊天记录文件路径（CSV/Excel）')
    parser.add_argument('--roster', required=True, help='成员名单文件路径（Excel）')
    parser.add_argument('--output', default='output', help='输出目录')
    parser.add_argument('--config', default='config.yaml', help='配置文件路径')
    parser.add_argument('--skip-images', action='store_true', help='跳过图片处理')
    parser.add_argument('--period', default=None, help='评估周期（如2026-04）')
    parser.add_argument('--ai-provider', default=None, help='AI提供商：workbuddy/openai/zhipu')
    return parser.parse_args()


def load_config(config_path: str) -> dict:
    """加载配置文件"""
    import yaml
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except:
        return {
            'evaluation': {
                'weights': {
                    'timeliness': 0.20,
                    'accuracy': 0.35,
                    'professionalism': 0.25,
                    'extension': 0.20
                }
            },
            'medical': {
                'subjects': ['nursing', 'clinical', 'pharmacology', 'anatomy']
            }
        }


def main():
    print("="*60)
    print("    兼职答疑AI评估系统 v1.0")
    print("="*60)

    args = parse_args()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    period = args.period or datetime.now().strftime('%Y-%m')
    config = load_config(args.config)

    # ========== Step 1: 数据预处理 ==========
    print("\n[Step 1/4] 数据预处理...")
    preprocessor = ChatPreprocessor(config)

    qa_pairs_path = output_dir / 'qa_pairs.json'
    preprocessor.run(
        chat_path=args.chat,
        roster_path=args.roster,
        output_path=str(qa_pairs_path)
    )

    # ========== Step 2: 图片处理 ==========
    print("\n[Step 2/4] 图片处理...")

    with open(qa_pairs_path, 'r', encoding='utf-8') as f:
        qa_pairs = json.load(f)

    if not args.skip_images and qa_pairs:
        has_images = any(qa.get('question_images') or qa.get('answer_images') for qa in qa_pairs)
        if has_images:
            print("检测到图片，开始处理...")
            image_handler = ImageHandler({
                'output_dir': str(output_dir / 'images')
            })
            qa_pairs = image_handler.process_qa_images(qa_pairs)
            enhanced_path = output_dir / 'qa_pairs_enriched.json'
            image_handler.save(qa_pairs, str(enhanced_path))
        else:
            print("未检测到图片，跳过图片处理")
            for qa in qa_pairs:
                qa['full_question'] = qa.get('question_content', '')
                qa['full_answer'] = qa.get('answer_content', '')

    # ========== Step 3: AI评估 ==========
    print("\n[Step 3/4] AI评估...")

    evaluator = AnswerEvaluator(config)
    evaluator_config = {
        'weights': config.get('evaluation', {}).get('weights', {
            'timeliness': 0.20,
            'accuracy': 0.35,
            'professionalism': 0.25,
            'extension': 0.20
        })
    }

    results = evaluator.evaluate_batch(qa_pairs, delay=1.0)

    scores_path = output_dir / 'evaluation_results.json'
    evaluator.export_results(results, str(scores_path))

    # ========== Step 4: 生成报表 ==========
    print("\n[Step 4/4] 生成报表...")

    reporter = PerformanceReporter(evaluator_config)
    staff_stats = reporter.aggregate_by_staff(results)

    summary = reporter.generate_summary_text(results, staff_stats, period)
    print(summary)

    excel_path = output_dir / f'绩效报告_{period}.xlsx'
    reporter.generate_excel_report(results, str(excel_path), period)

    print("\n" + "="*60)
    print("    评估完成！")
    print("="*60)
    print(f"\n输出文件：")
    print(f"  - 问答对数据：{qa_pairs_path}")
    print(f"  - 评估结果：{scores_path}")
    print(f"  - 绩效报表：{excel_path}")


if __name__ == '__main__':
    main()
