# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 评估引擎
功能：构建评估Prompt、调用AI、解析结果
"""

import json
import time
import re
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from enum import Enum


class EvaluationDimension(Enum):
    """评估维度"""
    TIMELINESS = "timeliness"          # 及时性
    ACCURACY = "accuracy"              # 准确性
    PROFESSIONALISM = "professionalism" # 专业表达
    EXTENSION = "extension"            # 扩展内容


@dataclass
class EvaluationResult:
    """单条评估结果"""
    qa_id: str
    staff_name: str
    student_name: str

    # 各维度得分（0-100）
    timeliness_score: float
    accuracy_score: float
    professionalism_score: float
    extension_score: float

    # 综合得分
    total_score: float

    # 详细评价
    evaluation: str                    # AI给出的评价
    strengths: List[str]               # 优点
    weaknesses: List[str]              # 不足
    suggestions: List[str]              # 建议

    # 元数据
    subject: str
    response_minutes: float


class EvaluationPromptBuilder:
    """评估Prompt构建器"""

    # 科目上下文
    SUBJECT_CONTEXTS = {
        'nursing': {
            'name': '护理学',
            'description': '涵盖基础护理学、内科护理学、外科护理学、妇产科护理学、儿科护理学等',
            'key_points': ['护理措施', '护理诊断', '护理程序', '健康宣教', '病情观察', '护理操作']
        },
        'clinical': {
            'name': '临床医学',
            'description': '涵盖诊断学、内科学、外科学、临床常见疾病诊疗',
            'key_points': ['临床症状', '体征', '鉴别诊断', '治疗方案', '辅助检查', '预后']
        },
        'pharmacology': {
            'name': '药理学',
            'description': '涵盖临床常用药物的药理作用、适应症、禁忌症、不良反应',
            'key_points': ['药物机制', '用法用量', '不良反应', '药物相互作用', '用药注意事项']
        },
        'anatomy': {
            'name': '解剖学',
            'description': '涵盖系统解剖学、局部解剖学、影像解剖学',
            'key_points': ['器官结构', '毗邻关系', '血管神经', '体表标志', '变异畸形']
        },
        'general': {
            'name': '通用医学',
            'description': '涵盖医学基础知识、常见问题答疑',
            'key_points': ['基础知识', '概念理解', '学习技巧', '考点分析']
        }
    }

    # 评估维度说明
    DIMENSION_GUIDES = {
        'timeliness': """
## 及时性评分标准（满分100）
- ≤10分钟：100分
- 10-30分钟：90分
- 30-60分钟：80分
- 1-2小时：60分
- 2-4小时：40分
- >4小时：20分
- 次日及以后：0分
""",
        'accuracy': """
## 准确性评分标准（满分100）
- 答案完全正确，无错误：90-100分
- 答案基本正确，有小瑕疵：75-89分
- 答案部分正确，存在错误：50-74分
- 答案错误或误导：0-49分
扣分项：
- 关键知识点错误：-30分
- 概念混淆：-20分
- 数字/剂量错误：-25分
- 遗漏重要信息：-15分
""",
        'professionalism': """
## 专业表达评分标准（满分100）
- 语言规范、逻辑清晰、医学术语准确：90-100分
- 表达基本规范，有少量表达问题：75-89分
- 表达欠规范，有明显口语化或逻辑混乱：50-74分
- 表达混乱、错别字多、严重不规范：0-49分
扣分项：
- 错别字：-5分/个
- 逻辑混乱：-15分
- 医学术语错误：-20分
- 过度口语化：-10分
加分项：
- 条理清晰（分点回答）：+10分
- 语言亲切有鼓励性：+5分
""",
        'extension': """
## 扩展内容评分标准（满分100）
- 主动扩展2个及以上相关考点/知识点：90-100分
- 主动扩展1个相关考点/知识点：70-89分
- 简单提及但未展开：50-69分
- 仅回答问题，无任何扩展：30-49分
- 完全未回答或敷衍：0-29分
加分项：
- 提供记忆口诀/技巧：+15分
- 举一反三关联类似题目：+10分
- 提示相关考点/出题方向：+10分
- 鼓励学员学习积极性：+5分
"""
    }

    def build_system_prompt(self) -> str:
        """构建系统提示词"""
        return """你是兼职答疑质量评估专家，专门评估医学考试答疑群中兼职员工的回复质量。

你的任务是：
1. 根据提供的问答对，从多个维度评估员工回复的质量
2. 给出客观、公正、有建设性的评分和反馈
3. 帮助兼职员工提升答疑水平

评估背景：
- 这是一个医学考试（护理学、临床医学、药理学等）在线答疑群
- 兼职员工需要及时、准确、专业地回答学员的问题
- 回复质量直接影响学员的学习效果和体验

输出要求：
1. 从4个维度评分：及时性、准确性、专业表达、扩展内容
2. 每个维度给出分数（0-100）和简要说明
3. 综合得分 = 及时性×0.20 + 准确性×0.35 + 专业表达×0.25 + 扩展内容×0.20
4. 列出优点、不足和改进建议

请开始评估。"""

    def build_evaluation_prompt(self, qa_pair: Dict, context: Optional[Dict] = None) -> str:
        """
        构建单条评估Prompt
        """
        subject = qa_pair.get('subject', 'general')
        subject_info = self.SUBJECT_CONTEXTS.get(subject, self.SUBJECT_CONTEXTS['general'])

        prompt = f"""
{'='*60}
评估任务
{'='*60}

【基本信息】
- 答疑科目：{subject_info['name']}
- 学员姓名：{qa_pair.get('student_name', '未知')}
- 员工姓名：{qa_pair.get('staff_name', '未知')}
- 响应时长：{qa_pair.get('response_minutes', 0):.0f}分钟
- 评估ID：{qa_pair.get('question_id', 'unknown')}

【学员提问】
{qa_pair.get('full_question', qa_pair.get('question_content', '无'))}

【员工回复】
{qa_pair.get('full_answer', qa_pair.get('answer_content', '无'))}

{'='*60}
评估维度
{'='*60}

{self.DIMENSION_GUIDES['timeliness']}
{self.DIMENSION_GUIDES['accuracy']}
{self.DIMENSION_GUIDES['professionalism']}
{self.DIMENSION_GUIDES['extension']}

{'='*60}
评分格式要求
{'='*60}

请按以下JSON格式输出评估结果：
{{
    "timeliness_score": [及时性分数],
    "accuracy_score": [准确性分数],
    "professionalism_score": [专业表达分数],
    "extension_score": [扩展内容分数],
    "total_score": [综合得分],
    "evaluation": "[100字以内的总体评价]",
    "strengths": ["优点1", "优点2"],
    "weaknesses": ["不足1", "不足2"],
    "suggestions": ["建议1", "建议2"]
}}

请确保评分有理有据，评价客观真实。"""

        if context and context.get('standard_answer'):
            prompt += f"""

{'='*60}
参考标准答案（如有）
{'='*60}
{context['standard_answer']}
"""

        return prompt

    def build_batch_prompt(self, qa_pairs: List[Dict], batch_size: int = 5) -> List[str]:
        """构建批量评估Prompt"""
        prompts = []
        for i in range(0, len(qa_pairs), batch_size):
            batch = qa_pairs[i:i+batch_size]
            batch_prompts = [self.build_evaluation_prompt(qa) for qa in batch]
            prompts.append('\n\n---\n\n'.join(batch_prompts))
        return prompts


class AnswerEvaluator:
    """答疑评估器"""

    def __init__(self, config: Optional[Dict] = None, ai_client=None):
        self.config = config or {}
        self.prompt_builder = EvaluationPromptBuilder()
        self.ai_client = ai_client
        self.weights = self.config.get('weights', {
            'timeliness': 0.20,
            'accuracy': 0.35,
            'professionalism': 0.25,
            'extension': 0.20
        })

    def calculate_timeliness_score(self, response_minutes: float) -> float:
        """计算及时性得分（基于规则）"""
        if response_minutes <= 10:
            return 100
        elif response_minutes <= 30:
            return 90 + (30 - response_minutes) / 20 * 10
        elif response_minutes <= 60:
            return 80 + (60 - response_minutes) / 30 * 10
        elif response_minutes <= 120:
            return 60 + (120 - response_minutes) / 60 * 20
        elif response_minutes <= 240:
            return 40 + (240 - response_minutes) / 120 * 20
        elif response_minutes <= 1440:
            return 20 * (1440 - response_minutes) / 1200
        else:
            return 0

    def calculate_total_score(self, timeliness: float, accuracy: float,
                              professionalism: float, extension: float) -> float:
        """计算综合得分"""
        return (timeliness * self.weights['timeliness'] +
                accuracy * self.weights['accuracy'] +
                professionalism * self.weights['professionalism'] +
                extension * self.weights['extension'])

    def evaluate_single(self, qa_pair: Dict,
                        context: Optional[Dict] = None) -> EvaluationResult:
        """
        评估单条问答
        如果配置了AI客户端则调用AI，否则使用规则计算（仅及时性）
        """
        prompt = self.prompt_builder.build_evaluation_prompt(qa_pair, context)
        system_prompt = self.prompt_builder.build_system_prompt()

        if self.ai_client:
            response = self.ai_client.chat(system=system_prompt, user=prompt)
            result_data = self._parse_ai_response(response)
        else:
            timeliness = self.calculate_timeliness_score(qa_pair.get('response_minutes', 999))
            result_data = {
                'timeliness_score': timeliness,
                'accuracy_score': 0,
                'professionalism_score': 0,
                'extension_score': 0,
                'total_score': timeliness * self.weights['timeliness'],
                'evaluation': '[需要AI完整评估]',
                'strengths': [],
                'weaknesses': ['AI评估接口未配置'],
                'suggestions': ['请配置AI接口']
            }

        return EvaluationResult(
            qa_id=qa_pair.get('question_id', 'unknown'),
            staff_name=qa_pair.get('staff_name', 'unknown'),
            student_name=qa_pair.get('student_name', 'unknown'),
            timeliness_score=result_data.get('timeliness_score', 0),
            accuracy_score=result_data.get('accuracy_score', 0),
            professionalism_score=result_data.get('professionalism_score', 0),
            extension_score=result_data.get('extension_score', 0),
            total_score=result_data.get('total_score', 0),
            evaluation=result_data.get('evaluation', ''),
            strengths=result_data.get('strengths', []),
            weaknesses=result_data.get('weaknesses', []),
            suggestions=result_data.get('suggestions', []),
            subject=qa_pair.get('subject', 'general'),
            response_minutes=qa_pair.get('response_minutes', 0)
        )

    def _parse_ai_response(self, response: str) -> Dict:
        """解析AI响应"""
        try:
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass

        return {
            'timeliness_score': 0,
            'accuracy_score': 0,
            'professionalism_score': 0,
            'extension_score': 0,
            'total_score': 0,
            'evaluation': '解析失败',
            'strengths': [],
            'weaknesses': ['无法解析AI响应'],
            'suggestions': []
        }

    def evaluate_batch(self, qa_pairs: List[Dict],
                       delay: float = 1.0,
                       callback=None) -> List[EvaluationResult]:
        """
        批量评估

        参数：
            qa_pairs: 问答对列表
            delay: 批次间延迟（秒）
            callback: 每条完成后的回调函数
        """
        results = []
        total = len(qa_pairs)

        for i, qa in enumerate(qa_pairs):
            staff = qa.get('staff_name', 'unknown')
            print(f"[评估中] {i+1}/{total} - {staff}")

            result = self.evaluate_single(qa)
            results.append(result)

            if callback:
                callback(result)

            if i < total - 1:
                time.sleep(delay)

        return results

    def export_results(self, results: List[EvaluationResult],
                       output_path: str = 'evaluation_results.json'):
        """导出评估结果"""
        data = [asdict(r) for r in results]
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"[OK] 评估结果已保存至: {output_path}")
        return output_path


# 使用示例
if __name__ == '__main__':
    evaluator = AnswerEvaluator()

    test_qa = {
        'question_id': 'q001',
        'staff_name': '张三',
        'student_name': '李四',
        'response_minutes': 25,
        'subject': 'nursing',
        'question_content': '请问青霉素过敏性休克的急救措施有哪些？',
        'answer_content': '青霉素过敏性休克的急救：1.立即停药，平卧位；2.肾上腺素0.5-1mg皮下或肌肉注射，必要时重复；3.吸氧，保持呼吸道通畅；4.抗过敏，地塞米松10mg静注；5.补充血容量；6.密切观察生命体征。记忆口诀：停、肾、氧、激、补、观。',
        'full_question': '请问青霉素过敏性休克的急救措施有哪些？',
        'full_answer': '青霉素过敏性休克的急救：1.立即停药，平卧位；2.肾上腺素0.5-1mg皮下或肌肉注射，必要时重复；3.吸氧，保持呼吸道通畅；4.抗过敏，地塞米松10mg静注；5.补充血容量；6.密切观察生命体征。记忆口诀：停、肾、氧、激、补、观。'
    }

    result = evaluator.evaluate_single(test_qa)
    print(f"评估结果：{result.total_score:.1f}分")
    print(f"及时性：{result.timeliness_score:.1f}")
    print(f"准确性：{result.accuracy_score:.1f}")
    print(f"专业表达：{result.professionalism_score:.1f}")
    print(f"扩展内容：{result.extension_score:.1f}")
