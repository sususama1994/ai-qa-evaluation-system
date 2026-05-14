# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 数据预处理模块
功能：加载聊天记录、匹配身份、提取问答对
"""

import pandas as pd
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict


@dataclass
class ChatMessage:
    """单条聊天消息"""
    sender: str           # 发送者姓名
    sender_id: str       # 发送者ID（如果有）
    role: str            # 身份类型：supervisor（督学=员工=代表学员提问）/ parttime（兼职老师=被评估者）/ unknown
    is_employee: bool    # 是否为员工（督学）【是】= 代表学员提问；【否】= 兼职老师需评分
    content: str         # 消息内容
    timestamp: datetime   # 发送时间
    image_urls: List[str] # 图片URL列表
    is_question: bool    # 是否为提问


@dataclass
class QAPair:
    """问答对"""
    question_id: str
    answer_id: str
    supervisor_name: str  # 督学姓名（提问者，代表学员）
    parttime_name: str    # 兼职老师姓名（回答者，被评估者）
    question_time: datetime
    answer_time: datetime
    response_minutes: float  # 响应时长（分钟）
    question_content: str
    answer_content: str
    question_images: List[str]
    answer_images: List[str]
    subject: str  # 科目：nursing/clinical/pharmacology等


class ChatPreprocessor:
    """聊天记录预处理器"""

    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.members = {}  # 姓名 -> 身份信息
        self.parttime_prefixes = ['兼职', '兼职+', 'parttime']  # 兼职老师标识前缀

    def _extract_parttime_name(self, sender: str) -> str:
        """
        提取兼职老师真实姓名
        支持格式：兼职+XXX、兼职XXX、XXX（兼职）
        """
        # 移除前缀
        name = sender.strip()
        for prefix in self.parttime_prefixes:
            if name.startswith(prefix):
                name = name[len(prefix):]
                break
        # 移除括号中的兼职说明
        import re
        name = re.sub(r'[\(（【\[].*?[\)）】\]]', '', name).strip()
        return name if name else sender

    def load_member_roster(self, roster_path: str) -> Dict[str, Dict]:
        """
        加载成员名单Excel

        参数：
            roster_path: 名单文件路径，格式：
                姓名 | 是否员工 | 所属科目（可选）
                督学A | 是 | 护理学        ← 【是】= 督学（代表学员提问）
                兼职+刘志英 | 否 | 护理学  ← 【否】= 兼职老师（被评估者）

        身份说明：
            【是】= 督学（员工）→ 代表学员提问，是提问者
            【否】= 兼职老师 → 需要被评分，是回答者

        兼职老师标识：
            支持 兼职+XXX、兼职XXX 等格式
            自动提取真实姓名用于统计

        返回：
            成员字典 {姓名: {role, is_employee, subject, parttime_name, ...}}
        """
        # 根据文件扩展名选择读取方式
        if roster_path.lower().endswith('.csv'):
            df = pd.read_csv(roster_path, encoding='utf-8')
        else:
            df = pd.read_excel(roster_path)

        # 标准化列名
        df.columns = df.columns.str.strip()
        name_col = self._find_column(df.columns, ['姓名', '名字', 'name'])
        is_employee_col = self._find_column(df.columns, ['是否员工', '是否督学', '员工', '督学', 'is_employee'])
        subject_col = self._find_column(df.columns, ['科目', '学科', 'subject'])

        for _, row in df.iterrows():
            raw_name = str(row[name_col]).strip() if name_col else ''
            if not raw_name or raw_name == 'nan':
                continue

            # 解析是否员工字段
            emp_val = str(row[is_employee_col]).strip() if is_employee_col else ''
            is_employee = emp_val in ['是', 'yes', 'Yes', 'YES', 'true', 'True', 'TRUE', '1', '员工', '督学']

            # 提取兼职老师真实姓名
            if not is_employee:
                parttime_name = self._extract_parttime_name(raw_name)
            else:
                parttime_name = raw_name

            self.members[raw_name] = {
                'name': raw_name,
                'parttime_name': parttime_name,  # 兼职老师真实姓名
                'is_employee': is_employee,
                'subject': str(row[subject_col]).strip() if subject_col else 'general'
            }

        print(f"[OK] 已加载 {len(self.members)} 条成员信息")
        return self.members

    def load_chat_records(self, chat_path: str) -> pd.DataFrame:
        """
        加载聊天记录CSV/Excel

        参数：
            chat_path: 聊天记录文件路径
        返回：
            DataFrame
        """
        if chat_path.endswith('.csv'):
            df = pd.read_csv(chat_path, encoding='utf-8-sig')
        else:
            df = pd.read_excel(chat_path)

        df.columns = df.columns.str.strip()
        print(f"[OK] 已加载 {len(df)} 条聊天记录")
        return df

    def _find_column(self, columns: List[str], keywords: List[str]) -> Optional[str]:
        """模糊匹配列名"""
        for col in columns:
            col_lower = col.lower()
            for kw in keywords:
                if kw.lower() in col_lower:
                    return col
        return None

    def extract_fields(self, df: pd.DataFrame) -> List[ChatMessage]:
        """
        从DataFrame提取消息字段

        期望列（模糊匹配）：
            发送者/发送人/发言者/from
            内容/消息/message/text
            时间/时间戳/timestamp/datetime
            图片/image
        """
        sender_col = self._find_column(df.columns, ['发送者', '发送人', '发言者', 'from', 'speaker'])
        content_col = self._find_column(df.columns, ['内容', '消息', 'message', 'text', 'msg'])
        time_col = self._find_column(df.columns, ['时间', '时间戳', 'timestamp', 'datetime', 'time'])
        image_col = self._find_column(df.columns, ['图片', 'image', 'img', '图片链接'])

        messages = []
        for idx, row in df.iterrows():
            sender = str(row[sender_col]).strip() if sender_col else f'unknown_{idx}'
            content = str(row[content_col]) if content_col else ''

            # 匹配身份
            member_info = self.members.get(sender, {})

            # 如果名单中没有，尝试通过前缀判断是否是兼职老师
            if not member_info:
                is_employee = False
                for prefix in self.parttime_prefixes:
                    if prefix in sender and '兼职' in sender:
                        is_employee = False
                        break
                else:
                    # 默认督学（因为督学需要显式标记，兼职老师通过前缀识别）
                    is_employee = True
            else:
                is_employee = member_info.get('is_employee', True)

            # 【是】= 督学（提问者），【否】= 兼职老师（回答者）
            role = 'supervisor' if is_employee else 'parttime'

            # 提取兼职老师真实姓名
            if role == 'parttime':
                parttime_name = self._extract_parttime_name(sender)
            else:
                parttime_name = sender

            # 解析时间
            timestamp = None
            if time_col:
                try:
                    ts_val = row[time_col]
                    if isinstance(ts_val, str):
                        timestamp = pd.to_datetime(ts_val)
                    elif pd.notna(ts_val):
                        timestamp = ts_val
                except:
                    timestamp = datetime.now()

            # 提取图片URL
            image_urls = []
            if image_col and pd.notna(row[image_col]):
                img_val = str(row[image_col])
                # 支持逗号分隔或单个URL
                image_urls = [u.strip() for u in img_val.replace('；', ',').split(',') if u.strip()]

            # 判断是否为提问（督学发送的代表学员的提问）
            is_question = self._detect_question(content, role)

            messages.append(ChatMessage(
                sender=sender,
                sender_id=sender,
                role=role,
                is_employee=is_employee,
                content=content,
                timestamp=timestamp or datetime.now(),
                image_urls=image_urls,
                is_question=is_question
            ))

        print(f"[OK] 已解析 {len(messages)} 条消息")
        return messages

    def _detect_question(self, content: str, role: str) -> bool:
        """判断消息是否为提问"""
        if not content:
            return False

        # 督学（supervisor=员工=代表学员提问）优先判断为提问
        if role == 'supervisor':
            question_markers = ['?', '？', '怎么', '为什么', '什么', '如何', '请问', '求解', '不懂', '帮忙', '学员问', '学员反馈']
            return any(m in content for m in question_markers)

        # 兼职老师（parttime）可能也有追问
        if role == 'parttime':
            return '?' in content or '？' in content

        return False

    def _normalize_content(self, content: str) -> str:
        """
        标准化内容用于相似度比较
        - 移除多余空白
        - 移除常见标注符号
        - 转小写
        """
        if not content:
            return ''
        import re
        # 移除多余空白
        content = re.sub(r'\s+', ' ', content)
        # 移除常见标注
        content = re.sub(r'[【】\[\]（）()【】]', '', content)
        # 移除开头的序号（如"1."、"（1）"等）
        content = re.sub(r'^[\d一二三四五六七八九十]+[.、)）\s]+', '', content)
        return content.strip().lower()

    def _is_duplicate_answer(self, new_content: str, existing_content: str,
                              similarity_threshold: float = 0.85) -> bool:
        """
        检测是否为重复答疑
        使用简单的字符串包含+长度比例判断

        参数：
            new_content: 新答疑内容
            existing_content: 已有的答疑内容
            similarity_threshold: 相似度阈值

        返回：
            True 表示是重复，False 表示不是重复
        """
        if not new_content or not existing_content:
            return False

        new_norm = self._normalize_content(new_content)
        exist_norm = self._normalize_content(existing_content)

        if len(new_norm) < 20 or len(exist_norm) < 20:
            return False

        # 完全包含关系
        if exist_norm in new_norm:
            ratio = len(exist_norm) / len(new_norm)
            if ratio > similarity_threshold:
                return True
        elif new_norm in exist_norm:
            ratio = len(new_norm) / len(exist_norm)
            if ratio > similarity_threshold:
                return True

        return False

    def match_qa_pairs(self, messages: List[ChatMessage],
                       max_gap_minutes: int = 120,
                       enable_deduplication: bool = True) -> List[QAPair]:
        """
        匹配问答对

        逻辑：
        1. 按时间排序
        2. 督学提问（supervisor/员工=是）→ 兼职老师回复（parttime=否），匹配为一对
        3. 同一兼职老师的连续回复，归属最近一个未回答的提问
        4. 超出max_gap_minutes的视为无效回复
        5. 同内容去重：同一兼职老师对同一问题的相似答疑只保留第一条

        参数：
            messages: 消息列表
            max_gap_minutes: 允许的最大时间间隔
            enable_deduplication: 是否启用同内容去重
        返回：
            问答对列表
        """
        # 按时间排序
        sorted_msgs = sorted(messages, key=lambda x: x.timestamp)

        qa_pairs = []
        pending_questions = []  # 待回答的提问队列

        # 用于记录同一兼职老师对同一问题的答疑，用于去重
        # key: (问题前50字, 兼职老师真实姓名), value: 第一条答疑内容
        question_teacher_answers = {}

        duplicate_count = 0  # 重复答疑计数

        for msg in sorted_msgs:
            # 兼职老师（parttime=否）回复，是被评估的回答者
            if msg.role == 'parttime' and msg.content and not msg.is_question:
                # 提取兼职老师真实姓名
                parttime_name = self._extract_parttime_name(msg.sender)

                # 找对应的提问
                if not pending_questions:
                    continue

                question = pending_questions.pop(0)

                # 计算响应时长
                resp_minutes = (msg.timestamp - question.timestamp).total_seconds() / 60

                # 过滤超时
                if resp_minutes > max_gap_minutes:
                    print(f"[!] 响应超时 {resp_minutes:.0f}分钟，已跳过")
                    pending_questions.insert(0, question)
                    continue

                # ========== 同内容去重 ==========
                if enable_deduplication:
                    # 生成问题摘要（用于去重的key）
                    question_key = self._normalize_content(question.content)[:50]
                    dedup_key = (question_key, parttime_name)

                    if dedup_key in question_teacher_answers:
                        # 已有该兼职老师对同一问题的答疑，检查内容相似度
                        existing_content = question_teacher_answers[dedup_key]
                        if self._is_duplicate_answer(msg.content, existing_content):
                            duplicate_count += 1
                            print(f"[*] 重复答疑跳过: {parttime_name} - {question_key[:30]}...")
                            continue
                        # 内容不相似，视为追问/补充回答，保留

                # 识别科目
                subject = self._detect_subject(msg.content + question.content)

                qa_pair = QAPair(
                    question_id=f"q_{question.sender}_{question.timestamp.strftime('%Y%m%d%H%M%S')}",
                    answer_id=f"a_{msg.sender}_{msg.timestamp.strftime('%Y%m%d%H%M%S')}",
                    supervisor_name=question.sender,  # 督学（提问者）
                    parttime_name=parttime_name,     # 兼职老师真实姓名
                    question_time=question.timestamp,
                    answer_time=msg.timestamp,
                    response_minutes=resp_minutes,
                    question_content=question.content,
                    answer_content=msg.content,
                    question_images=question.image_urls,
                    answer_images=msg.image_urls,
                    subject=subject
                )
                qa_pairs.append(qa_pair)

                # 记录用于去重
                if enable_deduplication:
                    question_key = self._normalize_content(question.content)[:50]
                    dedup_key = (question_key, parttime_name)
                    question_teacher_answers[dedup_key] = msg.content

            # 督学（supervisor=员工=是）提问，是提问者
            elif msg.role == 'supervisor' and msg.is_question:
                # 新提问入队
                pending_questions.append(msg)

        print(f"[OK] 匹配到 {len(qa_pairs)} 对有效问答")
        if duplicate_count > 0:
            print(f"[*] 去重过滤: {duplicate_count} 条重复答疑")
        if pending_questions:
            print(f"[!] 仍有 {len(pending_questions)} 个提问未被回复")

        return qa_pairs

    def _detect_subject(self, content: str) -> str:
        """识别科目"""
        subject_keywords = {
            'nursing': ['护理', '护士', '护理措施', '护理诊断', '护理程序', '基础护理'],
            'clinical': ['临床', '诊断', '症状', '体征', '鉴别诊断', '治疗方案'],
            'pharmacology': ['药理', '药物', '剂量', '不良反应', '禁忌', '用药'],
            'anatomy': ['解剖', '结构', '器官', '组织', '骨骼', '肌肉'],
            'physiology': ['生理', '功能', '代谢', '调节', '机制'],
            'pathology': ['病理', '病变', '病因', '发病', '病理生理']
        }

        content_lower = content.lower()
        for subject, keywords in subject_keywords.items():
            if any(kw in content for kw in keywords):
                return subject

        return 'general'

    def run(self, chat_path: str, roster_path: str,
            output_path: str = 'qa_pairs.json') -> str:
        """运行完整预处理流程"""
        print("\n=== 开始数据预处理 ===\n")

        # Step 1: 加载成员名单
        self.load_member_roster(roster_path)

        # Step 2: 加载聊天记录
        df = self.load_chat_records(chat_path)

        # Step 3: 解析消息
        messages = self.extract_fields(df)

        # Step 4: 匹配问答对
        qa_pairs = self.match_qa_pairs(messages)

        # Step 5: 导出
        output_data = [asdict(pair) for pair in qa_pairs]
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)

        print(f"\n[OK] 预处理完成，结果已保存至: {output_path}")
        return output_path


# 使用示例
if __name__ == '__main__':
    preprocessor = ChatPreprocessor()
    preprocessor.run(
        chat_path='data/聊天记录_2026-04.xlsx',
        roster_path='data/成员名单.xlsx',
        output_path='output/qa_pairs.json'
    )
