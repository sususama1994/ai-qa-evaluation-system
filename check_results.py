import json

with open('output/ticket_evaluation_new/evaluation_results.json', 'r', encoding='utf-8') as f:
    results = json.load(f)

zero_scores = [r for r in results if r['score'] == 0]
print('评分为0的记录数:', len(zero_scores))
print()

for r in zero_scores[:3]:
    print('='*50)
    print('场景:', r['scene_type'])
    print('科目:', r['subject'])
    print('正确答案:', r['correct_answer'])
    print('回复长度:', len(r['reply_content']))
    print('评分:', r['score'])
    print('理由:', r['reason'])
