# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 报表生成器
功能：生成个人评估明细、月度绩效汇总Excel报表
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Optional
from collections import defaultdict
from dataclasses import asdict

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    openpyxl = None


class PerformanceReporter:
    """绩效报表生成器"""

    # 等级定义
    GRADES = [
        (90, '⭐优秀', '00BFFF'),
        (80, '良好', '00CED1'),
        (70, '合格', 'FFD700'),
        (60, '需改进', 'FF8C00'),
        (0, '不合格', 'FF4500')
    ]

    # 各维度名称映射
    DIMENSION_NAMES = {
        'timeliness_score': '及时性',
        'accuracy_score': '准确性',
        'professionalism_score': '专业表达',
        'extension_score': '扩展内容',
        'total_score': '综合得分'
    }

    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.weights = self.config.get('weights', {
            'timeliness': 0.20,
            'accuracy': 0.35,
            'professionalism': 0.25,
            'extension': 0.20
        })

    def get_grade(self, score: float) -> tuple:
        """获取评分等级"""
        for threshold, name, color in self.GRADES:
            if score >= threshold:
                return name, color
        return self.GRADES[-1][1], self.GRADES[-1][2]

    def aggregate_by_staff(self, results: List) -> Dict[str, Dict]:
        """按员工聚合评估结果"""
        staff_stats = defaultdict(lambda: {
            'total_count': 0,
            'total_timeliness': 0,
            'total_accuracy': 0,
            'total_professionalism': 0,
            'total_extension': 0,
            'total_response_time': 0,
            'timely_count': 0,
            'details': []
        })

        for r in results:
            staff = r.staff_name if hasattr(r, 'staff_name') else r.get('staff_name', 'unknown')
            stats = staff_stats[staff]

            stats['total_count'] += 1
            stats['total_timeliness'] += r.timeliness_score if hasattr(r, 'timeliness_score') else r.get('timeliness_score', 0)
            stats['total_accuracy'] += r.accuracy_score if hasattr(r, 'accuracy_score') else r.get('accuracy_score', 0)
            stats['total_professionalism'] += r.professionalism_score if hasattr(r, 'professionalism_score') else r.get('professionalism_score', 0)
            stats['total_extension'] += r.extension_score if hasattr(r, 'extension_score') else r.get('extension_score', 0)
            stats['total_response_time'] += r.response_minutes if hasattr(r, 'response_minutes') else r.get('response_minutes', 0)

            resp_time = r.response_minutes if hasattr(r, 'response_minutes') else r.get('response_minutes', 999)
            if resp_time <= 30:
                stats['timely_count'] += 1

            stats['details'].append(r)

        for staff, stats in staff_stats.items():
            count = stats['total_count']
            if count > 0:
                stats['avg_timeliness'] = stats['total_timeliness'] / count
                stats['avg_accuracy'] = stats['total_accuracy'] / count
                stats['avg_professionalism'] = stats['total_professionalism'] / count
                stats['avg_extension'] = stats['total_extension'] / count
                stats['avg_total_score'] = (
                    stats['avg_timeliness'] * self.weights['timeliness'] +
                    stats['avg_accuracy'] * self.weights['accuracy'] +
                    stats['avg_professionalism'] * self.weights['professionalism'] +
                    stats['avg_extension'] * self.weights['extension']
                )
                stats['avg_response_time'] = stats['total_response_time'] / count
                stats['timely_rate'] = stats['timely_count'] / count * 100
                stats['coverage_rate'] = count / count * 100
                stats['grade'], stats['grade_color'] = self.get_grade(stats['avg_total_score'])

        return dict(staff_stats)

    def calculate_performance_score(self, staff_data: Dict,
                                   all_staff_avg: float) -> Dict:
        """计算月度绩效综合分"""
        quality_score = staff_data.get('avg_total_score', 0)
        target_count = 10
        completion_rate = min(staff_data.get('total_count', 0) / target_count * 100, 100)
        timely_rate = staff_data.get('timely_rate', 0)

        if staff_data.get('avg_total_score', 0) > all_staff_avg * 1.1:
            rank_bonus = 10
        elif staff_data.get('avg_total_score', 0) > all_staff_avg:
            rank_bonus = 5
        else:
            rank_bonus = 0

        performance_score = (
            quality_score * 0.50 +
            completion_rate * 0.25 +
            timely_rate * 0.15 +
            rank_bonus
        )

        return {
            'performance_score': performance_score,
            'quality_score': quality_score,
            'completion_rate': completion_rate,
            'timely_rate': timely_rate,
            'rank_bonus': rank_bonus
        }

    def generate_excel_report(self, results: List, output_path: str,
                               period: str = None) -> str:
        """生成Excel报表"""
        if not openpyxl:
            raise ImportError("请安装openpyxl: pip install openpyxl")

        if not period:
            period = datetime.now().strftime('%Y-%m')

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        wb = openpyxl.Workbook()

        self._create_detail_sheet(wb, results, period)
        staff_stats = self.aggregate_by_staff(results)
        self._create_staff_summary_sheet(wb, staff_stats, period)
        self._create_performance_sheet(wb, staff_stats, period)

        wb.save(output_path)
        print(f"[OK] Excel报表已生成: {output_path}")
        return output_path

    def _create_detail_sheet(self, wb, results: List, period: str):
        """创建评估明细Sheet"""
        ws = wb.active
        ws.title = "评估明细"

        headers = [
            '评估ID', '员工姓名', '学员姓名', '答疑科目', '响应时长(分钟)',
            '及时性', '准确性', '专业表达', '扩展内容', '综合得分', '等级', '评价'
        ]
        ws.append(headers)

        for r in results:
            grade, _ = self.get_grade(r.total_score if hasattr(r, 'total_score') else r.get('total_score', 0))
            ws.append([
                r.qa_id if hasattr(r, 'qa_id') else r.get('question_id', ''),
                r.staff_name if hasattr(r, 'staff_name') else r.get('staff_name', ''),
                r.student_name if hasattr(r, 'student_name') else r.get('student_name', ''),
                r.subject if hasattr(r, 'subject') else r.get('subject', ''),
                f"{r.response_minutes:.0f}" if hasattr(r, 'response_minutes') else f"{r.get('response_minutes', 0):.0f}",
                f"{r.timeliness_score:.1f}" if hasattr(r, 'timeliness_score') else f"{r.get('timeliness_score', 0):.1f}",
                f"{r.accuracy_score:.1f}" if hasattr(r, 'accuracy_score') else f"{r.get('accuracy_score', 0):.1f}",
                f"{r.professionalism_score:.1f}" if hasattr(r, 'professionalism_score') else f"{r.get('professionalism_score', 0):.1f}",
                f"{r.extension_score:.1f}" if hasattr(r, 'extension_score') else f"{r.get('extension_score', 0):.1f}",
                f"{r.total_score:.1f}" if hasattr(r, 'total_score') else f"{r.get('total_score', 0):.1f}",
                grade,
                r.evaluation if hasattr(r, 'evaluation') else r.get('evaluation', '')
            ])

        self._format_sheet(ws, headers)

    def _create_staff_summary_sheet(self, wb, staff_stats: Dict, period: str):
        """创建员工汇总Sheet"""
        ws = wb.create_sheet("员工汇总")

        headers = [
            '员工姓名', '回复总数', '平均及时性', '平均准确性', '平均专业表达',
            '平均扩展内容', '综合得分', '平均响应时长(分钟)', '及时回复率(%)', '等级'
        ]
        ws.append(headers)

        sorted_staff = sorted(staff_stats.items(),
                            key=lambda x: x[1].get('avg_total_score', 0),
                            reverse=True)

        for staff_name, stats in sorted_staff:
            grade, _ = self.get_grade(stats.get('avg_total_score', 0))
            ws.append([
                staff_name,
                stats.get('total_count', 0),
                f"{stats.get('avg_timeliness', 0):.1f}",
                f"{stats.get('avg_accuracy', 0):.1f}",
                f"{stats.get('avg_professionalism', 0):.1f}",
                f"{stats.get('avg_extension', 0):.1f}",
                f"{stats.get('avg_total_score', 0):.1f}",
                f"{stats.get('avg_response_time', 0):.1f}",
                f"{stats.get('timely_rate', 0):.1f}",
                grade
            ])

        self._format_sheet(ws, headers)

    def _create_performance_sheet(self, wb, staff_stats: Dict, period: str):
        """创建绩效排名Sheet"""
        ws = wb.create_sheet("绩效排名")

        all_scores = [s.get('avg_total_score', 0) for s in staff_stats.values() if s.get('total_count', 0) > 0]
        all_staff_avg = sum(all_scores) / len(all_scores) if all_scores else 0

        headers = [
            '排名', '员工姓名', '绩效综合分', '答疑质量分', '回复完成率',
            '及时回复率', '等级', '绩效等级', '建议'
        ]
        ws.append(headers)

        performance_list = []
        for staff_name, stats in staff_stats.items():
            perf = self.calculate_performance_score(stats, all_staff_avg)
            perf['staff_name'] = staff_name
            perf['grade'], _ = self.get_grade(stats.get('avg_total_score', 0))
            performance_list.append(perf)

        performance_list.sort(key=lambda x: x['performance_score'], reverse=True)

        for rank, perf in enumerate(performance_list, 1):
            suggestions = []
            if perf['quality_score'] < 70:
                suggestions.append('答疑质量需提升')
            if perf['timely_rate'] < 60:
                suggestions.append('响应速度需加快')
            if perf['completion_rate'] < 80:
                suggestions.append('回复数量不足')

            grade, _ = self.get_grade(perf['performance_score'])

            ws.append([
                rank,
                perf['staff_name'],
                f"{perf['performance_score']:.1f}",
                f"{perf['quality_score']:.1f}",
                f"{perf['completion_rate']:.1f}",
                f"{perf['timely_rate']:.1f}",
                perf['grade'],
                grade,
                '; '.join(suggestions) if suggestions else '表现良好'
            ])

        self._format_sheet(ws, headers)

    def _format_sheet(self, ws, headers: List):
        """格式化Sheet"""
        ws.freeze_panes = 'A2'

        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_alignment = Alignment(horizontal='center', vertical='center')

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_alignment

        for col in range(1, len(headers) + 1):
            ws.column_dimensions[get_column_letter(col)].width = 16

        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for row in ws.iter_rows(min_row=1, max_row=ws.max_row,
                                min_col=1, max_col=len(headers)):
            for cell in row:
                cell.border = thin_border
                if cell.row > 1:
                    cell.alignment = Alignment(horizontal='center', vertical='center')

    def generate_summary_text(self, results: List, staff_stats: Dict,
                              period: str = None) -> str:
        """生成文本格式汇总"""
        if not period:
            period = datetime.now().strftime('%Y年%m月')

        total_count = len(results)
        staff_count = len(staff_stats)

        all_scores = [s.get('avg_total_score', 0) for s in staff_stats.values() if s.get('total_count', 0) > 0]
        avg_score = sum(all_scores) / len(all_scores) if all_scores else 0

        timely_count = sum(1 for r in results if (r.response_minutes if hasattr(r, 'response_minutes') else r.get('response_minutes', 999)) <= 30)
        timely_rate = timely_count / total_count * 100 if total_count > 0 else 0

        summary = f"""
╔══════════════════════════════════════════════════════════════╗
║            {period}兼职答疑绩效汇总报告                ║
╠══════════════════════════════════════════════════════════════╣
║  评估范围：{total_count}条答疑记录，{staff_count}位兼职员工             ║
║  全员平均分：{avg_score:.1f}分                                       ║
║  按时回复率：{timely_rate:.1f}%                                       ║
╚══════════════════════════════════════════════════════════════╝

【员工排名】
"""

        sorted_staff = sorted(staff_stats.items(),
                            key=lambda x: x[1].get('avg_total_score', 0),
                            reverse=True)

        for rank, (name, stats) in enumerate(sorted_staff, 1):
            grade, _ = self.get_grade(stats.get('avg_total_score', 0))
            summary += f"""
  {rank}. {name}
     回复条数：{stats.get('total_count', 0)}条
     综合得分：{stats.get('avg_total_score', 0):.1f}分 {grade}
     及时回复率：{stats.get('timely_rate', 0):.1f}%
     平均响应时长：{stats.get('avg_response_time', 0):.0f}分钟
"""

        summary += """
【评估维度说明】
  - 及时性（20%）：回复响应速度
  - 准确性（35%）：答案正确无误
  - 专业表达（25%）：条理清晰、用词规范
  - 扩展内容（20%）：关联考点、提供技巧
"""

        return summary


if __name__ == '__main__':
    reporter = PerformanceReporter()

    class MockResult:
        def __init__(self, qa_id, staff, student, timeliness, accuracy, professionalism, extension, resp_time):
            self.qa_id = qa_id
            self.staff_name = staff
            self.student_name = student
            self.timeliness_score = timeliness
            self.accuracy_score = accuracy
            self.professionalism_score = professionalism
            self.extension_score = extension
            self.total_score = timeliness*0.2 + accuracy*0.35 + professionalism*0.25 + extension*0.2
            self.response_minutes = resp_time
            self.subject = 'nursing'
            self.evaluation = '评估中'

    results = [
        MockResult('q001', '张三', '李四', 90, 85, 80, 75, 25),
        MockResult('q002', '张三', '王五', 85, 88, 82, 70, 35),
        MockResult('q003', '李四', '赵六', 95, 80, 78, 60, 15),
        MockResult('q004', '李四', '钱七', 70, 75, 72, 55, 90),
        MockResult('q005', '王五', '孙八', 60, 70, 68, 40, 150),
    ]

    staff_stats = reporter.aggregate_by_staff(results)
    print(reporter.generate_summary_text(results, staff_stats, '2026年4月'))
