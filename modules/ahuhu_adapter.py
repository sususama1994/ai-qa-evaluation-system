# -*- coding: utf-8 -*-
"""
阿虎医考聊天记录处理适配器
专门处理阿虎医考群导出的企业微信聊天记录
"""

import os
import sys
import json
import zipfile
import re
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
import pandas as pd
import openpyxl


@dataclass
class ChatMessage:
    """单条聊天消息"""
    date: str
    time: str
    msg_type: str          # 文本/图片
    content: str           # 消息内容
    sender: str            # 发送者
    is_staff: bool        # 是否员工
    department: str        # 员工部门
    group_name: str        # 群聊名称
    image_path: str        # 图片本地路径（如果有）
    timestamp: datetime    # 完整时间戳


@dataclass
class QAPair:
    """问答对"""
    question_id: str
    answer_id: str
    student_name: str
    staff_name: str
    question_time: datetime
    answer_time: datetime
    response_minutes: float
    question_content: str
    answer_content: str
    question_images: List[str]
    answer_images: List[str]
    subject: str


class AhuhuChatProcessor:
    """阿虎医考聊天记录处理器"""

    # 兼职员工关键词（用于识别员工）- 阿虎医考群特有的模式
    # 老师：阿虎医考督学xxx、阿虎督学xxx
    # 学员：兼职+xxx、及其他无前缀人员
    STAFF_KEYWORDS = ['阿虎医考督学', '阿虎督学']

    # 学员关键词（用于识别学员身份）
    STUDENT_KEYWORDS = ['兼职+']

    # 科目关键词
    SUBJECT_KEYWORDS = {
        'nursing': ['护理', '护士', '护师', '护理措施', '护理诊断'],
        'clinical': ['临床', '诊断', '症状', '体征', '治疗'],
        'pharmacology': ['药理', '药物', '剂量', '用药', '药品'],
        'anatomy': ['解剖', '结构', '器官', '组织'],
        'general': []
    }

    # 提问关键词
    QUESTION_MARKERS = ['?', '？', '怎么', '为什么', '什么', '如何', '请问', '求解', '不懂', '帮忙', '是不是', '对不对', '可以吗', '为什么不是']

    def __init__(self, excel_path: str, images_dir: str = None):
        self.excel_path = excel_path
        self.images_dir = images_dir or os.path.splitext(excel_path)[0] + '_images'
        self.df = None
        self.image_mapping = {}  # cell -> image_file
        self.messages = []

    def load_data(self) -> pd.DataFrame:
        """加载聊天记录"""
        print(f"加载聊天记录: {self.excel_path}")
        self.df = pd.read_excel(self.excel_path)
        print(f"共 {len(self.df)} 条消息")
        return self.df

    def extract_images_from_xlsx(self) -> Dict[str, str]:
        """
        从xlsx中提取图片并建立映射
        返回: {cell_address: local_image_path}
        """
        print(f"提取图片到: {self.images_dir}")
        Path(self.images_dir).mkdir(parents=True, exist_ok=True)

        mapping = {}

        # 从zip中提取图片
        with zipfile.ZipFile(self.excel_path, 'r') as zf:
            media_files = [f for f in zf.namelist() if f.startswith('xl/media/')]

            # 读取cellimages.xml.rels获取ID映射
            rels_content = None
            try:
                rels_content = zf.read('xl/_rels/cellimages.xml.rels').decode('utf-8')
            except:
                pass

            # 读取cellimages.xml获取图片位置
            cellimages_content = None
            try:
                cellimages_content = zf.read('xl/cellimages.xml').decode('utf-8')
            except:
                pass

            # 提取所有图片文件
            for media_file in media_files:
                if media_file.endswith(('.jpeg', '.jpg', '.png', '.gif', '.bmp')):
                    img_data = zf.read(media_file)
                    img_hash = hashlib.md5(img_data).hexdigest()[:8]
                    ext = os.path.splitext(media_file)[-1] or '.jpeg'
                    filename = f"img_{img_hash}{ext}"
                    local_path = os.path.join(self.images_dir, filename)

                    with open(local_path, 'wb') as f:
                        f.write(img_data)

                    mapping[media_file] = local_path

        self.image_mapping = mapping
        print(f"提取了 {len(mapping)} 个图片文件")
        return mapping

    def parse_messages(self) -> List[ChatMessage]:
        """
        解析所有消息
        """
        print("解析消息...")
        self.messages = []

        for idx, row in self.df.iterrows():
            date_val = row.get('日期', '')
            time_val = row.get('时间', '')
            msg_type = row.get('消息类型', '文本')
            content = str(row.get('消息内容', '')) if pd.notna(row.get('消息内容')) else ''
            sender = str(row.get('发送人', '')) if pd.notna(row.get('发送人')) else ''
            is_staff_val = row.get('是否员工', '否')
            department = str(row.get('员工部门', '')) if pd.notna(row.get('员工部门')) else ''
            group_name = str(row.get('群聊名称', '')) if pd.notna(row.get('群聊名称')) else ''

            # 处理DISPIMG公式
            image_path = None
            if 'DISPIMG' in content:
                # 提取图片ID
                match = re.search(r'DISPIMG\("([^"]+)"', content)
                if match:
                    img_id = match.group(1)
                    # 尝试在映射中找到对应图片
                    for orig_path, local_path in self.image_mapping.items():
                        if img_id in orig_path or img_id.lower() in orig_path.lower():
                            image_path = local_path
                            break

            # 解析时间（处理NaT/NaN）
            try:
                # 处理pandas的NaT
                if pd.isna(date_val):
                    dt = datetime.now()
                elif isinstance(date_val, datetime):
                    # 日期是datetime对象，时间可能是字符串
                    if pd.notna(time_val):
                        try:
                            time_str = str(time_val)
                            dt = datetime.combine(date_val.date(), datetime.strptime(time_str.split('.')[0], "%H:%M:%S").time())
                        except:
                            dt = date_val
                    else:
                        dt = date_val
                else:
                    date_str = str(date_val).split()[0] if date_val else ''
                    time_str = str(time_val) if pd.notna(time_val) and time_val else '00:00:00'
                    if date_str:
                        dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
                    else:
                        dt = datetime.now()
            except Exception as e:
                dt = datetime.now()

            # 判断是否员工（阿虎医考群特有逻辑）
            # 老师 = 阿虎医考督学xxx、阿虎督学xxx
            # 其他默认是学员
            sender_str = str(sender)
            if any(kw in sender_str for kw in self.STAFF_KEYWORDS):
                is_staff = True
            else:
                is_staff = False

            # 判断是否为提问
            is_question = self._is_question(content, is_staff)

            msg = ChatMessage(
                date=str(date_val),
                time=str(time_val),
                msg_type=str(msg_type),
                content=content,
                sender=sender,
                is_staff=is_staff,
                department=department,
                group_name=group_name,
                image_path=image_path,
                timestamp=dt
            )
            self.messages.append(msg)

        print(f"解析完成: {len(self.messages)} 条消息")
        staff_count = sum(1 for m in self.messages if m.is_staff)
        print(f"员工消息: {staff_count} 条 | 学员消息: {len(self.messages) - staff_count} 条")

        return self.messages

    def _is_question(self, content: str, is_staff: bool) -> bool:
        """判断是否为提问"""
        if not content or 'DISPIMG' in content:
            return False

        # 学员的问题
        if not is_staff:
            return any(marker in content for marker in self.QUESTION_MARKERS)

        # 员工也可能追问
        return '?' in content or '？' in content

    def _detect_subject(self, content: str) -> str:
        """识别科目"""
        content_lower = content.lower()
        for subject, keywords in self.SUBJECT_KEYWORDS.items():
            if any(kw in content for kw in keywords):
                return subject
        return 'general'

    def match_qa_pairs(self, max_gap_minutes: int = 300) -> List[QAPair]:
        """
        匹配问答对（改进版）
        逻辑：
        1. 学员发图片/提问 -> 任何人回复
        2. 老师回复 -> 作为标准答疑
        3. 学员互助回复 -> 也计入，但标记为非标准回复
        """
        print("匹配问答对...")

        # 按时间排序
        sorted_msgs = sorted(self.messages, key=lambda x: x.timestamp)

        qa_pairs = []
        pending_questions = []  # 待回答的提问队列

        for msg in sorted_msgs:
            content = msg.content

            # 跳过纯图片消息
            if 'DISPIMG' in content and len(content) < 50:
                continue

            # 跳过空消息和"稍等"类回复
            if not content or content.strip() in ['稍等', '好的', '嗯', '谢谢', '知道了']:
                continue

            # 判断是否学员提问（发图片 或 有问号 或 有问询性语言）
            is_question = (
                msg.image_path is not None or
                '?' in content or '？' in content or
                any(q in content for q in ['请问', '怎么', '为什么', '是不是', '对不对', '帮我', '求解', '不懂'])
            )

            # 学员提问
            if not msg.is_staff and is_question:
                pending_questions.append(msg)
                continue

            # 任何人回复（不只是老师）
            if msg.is_staff or (not msg.is_staff and pending_questions):
                if not pending_questions:
                    continue

                # 匹配最近一个提问（放宽条件：300分钟内）
                question = pending_questions.pop(0)

                # 计算响应时长
                resp_minutes = (msg.timestamp - question.timestamp).total_seconds() / 60

                # 过滤超时（放宽到5小时）
                if resp_minutes > max_gap_minutes or resp_minutes < 0:
                    pending_questions.insert(0, question)
                    continue

                # 收集图片
                question_images = []
                answer_images = []

                if msg.image_path:
                    answer_images.append(msg.image_path)
                if question.image_path:
                    question_images.append(question.image_path)

                subject = self._detect_subject(msg.content + question.content)

                # 标记回复者身份
                responder_type = 'teacher' if msg.is_staff else 'peer'

                qa_pairs.append(QAPair(
                    question_id=f"q_{question.sender}_{question.timestamp.strftime('%Y%m%d%H%M%S')}",
                    answer_id=f"a_{msg.sender}_{msg.timestamp.strftime('%Y%m%d%H%M%S')}",
                    student_name=question.sender,
                    staff_name=msg.sender,
                    question_time=question.timestamp,
                    answer_time=msg.timestamp,
                    response_minutes=resp_minutes,
                    question_content=question.content,
                    answer_content=msg.content,
                    question_images=question_images,
                    answer_images=answer_images,
                    subject=subject
                ))

        print(f"匹配到 {len(qa_pairs)} 对有效问答")
        if pending_questions:
            print(f"仍有 {len(pending_questions)} 个提问未被回复")

        return qa_pairs

    def generate_staff_summary(self, qa_pairs: List[QAPair]) -> Dict:
        """生成员工统计"""
        from collections import defaultdict

        staff_stats = defaultdict(lambda: {
            'total_replies': 0,
            'total_questions_answered': 0,
            'response_times': [],
            'subjects': defaultdict(int)
        })

        for qa in qa_pairs:
            staff = qa.staff_name
            staff_stats[staff]['total_replies'] += 1
            staff_stats[staff]['total_questions_answered'] += 1
            staff_stats[staff]['response_times'].append(qa.response_minutes)
            staff_stats[staff]['subjects'][qa.subject] += 1

        # 计算均值
        for staff, stats in staff_stats.items():
            times = stats['response_times']
            if times:
                stats['avg_response_time'] = sum(times) / len(times)
                stats['min_response_time'] = min(times)
                stats['max_response_time'] = max(times)
            else:
                stats['avg_response_time'] = 0

        return dict(staff_stats)

    def run(self, output_dir: str = 'output') -> Tuple[List[QAPair], Dict]:
        """运行完整流程"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Step 1: 加载数据
        self.load_data()

        # Step 2: 提取图片
        self.extract_images_from_xlsx()

        # Step 3: 解析消息
        self.parse_messages()

        # Step 4: 匹配问答对
        qa_pairs = self.match_qa_pairs()

        # Step 5: 生成员工统计
        staff_summary = self.generate_staff_summary(qa_pairs)

        # Step 6: 保存结果
        output_data = [asdict(qa) for qa in qa_pairs]
        output_path = os.path.join(output_dir, 'qa_pairs.json')
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)

        summary_path = os.path.join(output_dir, 'staff_summary.json')
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(staff_summary, f, ensure_ascii=False, indent=2, default=str)

        print(f"\n结果已保存:")
        print(f"  - 问答对: {output_path}")
        print(f"  - 员工统计: {summary_path}")

        return qa_pairs, staff_summary


def main():
    excel_path = 'C:/Users/Administrator/Downloads/客户群聊天记录2026-04-15.xlsx'
    images_dir = 'C:/Users/Administrator/Downloads/客户群聊天记录2026-04-15_images'
    output_dir = 'output'

    processor = AhuhuChatProcessor(excel_path, images_dir)
    qa_pairs, staff_summary = processor.run(output_dir)

    # 打印员工统计
    print("\n" + "=" * 60)
    print("员工答疑统计")
    print("=" * 60)
    for staff, stats in staff_summary.items():
        print(f"\n{staff}:")
        print(f"  回复条数: {stats['total_replies']}")
        print(f"  平均响应时间: {stats.get('avg_response_time', 0):.1f} 分钟")
        print(f"  科目分布: {dict(stats['subjects'])}")


if __name__ == '__main__':
    main()
