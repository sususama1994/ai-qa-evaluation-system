import json

with open('output/ticket_evaluation_new/evaluation_results.json', 'r', encoding='utf-8') as f:
    results = json.load(f)

zero_scores = [r for r in results if r['score'] == 0]

for idx, r in enumerate(zero_scores[:3]):
    print(f'=== 记录 {idx+1} ===')
    print('场景:', r['scene_type'])
    print('科目:', r['subject'])
    print('正确答案:', r['correct_answer'])
    print('回复长度:', len(r['reply_content']))
    print('评分:', r['score'])
    print('理由:', r['reason'])
    print()
    print('回复内容前200字:')
    content = r['reply_content'][:200]
    print(content)
    print()
    # 检查是否包含禁用词
    if '不知道' in r['reply_content']:
        print('包含禁用词: 不知道')
    if '不清楚' in r['reply_content']:
        print('包含禁用词: 不清楚')
    if '不会' in r['reply_content']:
        print('包含禁用词: 不会')
    print('='*60)
    print()
