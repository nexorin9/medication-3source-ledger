"""
统计摘要模块 - 出院带药三源一致性Ledger
提供各类统计分析和摘要生成功能
"""

from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime

from .data_models import BreakRecord, MedicationBreakType


def count_by_type(breaks: List[BreakRecord]) -> Dict[str, int]:
    """
    按断裂类型统计

    Args:
        breaks: 断裂记录列表

    Returns:
        {断裂类型: 数量} 字典
    """
    counts = defaultdict(int)
    for b in breaks:
        counts[b.break_type.value] += 1
    return dict(counts)


def count_by_department(breaks: List[BreakRecord]) -> Dict[str, int]:
    """
    按科室统计断裂记录

    Args:
        breaks: 断裂记录列表

    Returns:
        {科室: 数量} 字典
    """
    counts = defaultdict(int)
    for b in breaks:
        dept = b.department or "未知科室"
        counts[dept] += 1
    return dict(counts)


def count_by_drug(breaks: List[BreakRecord], top_n: int = 20) -> Dict[str, int]:
    """
    按药品统计断裂记录（高频断裂Top N）

    Args:
        breaks: 断裂记录列表
        top_n: 返回前 N 条

    Returns:
        {药品名称: 数量} 字典，按数量降序
    """
    counts = defaultdict(int)
    for b in breaks:
        counts[b.drug_name] += 1

    sorted_counts = sorted(counts.items(), key=lambda x: -x[1])
    if top_n:
        sorted_counts = sorted_counts[:top_n]
    return dict(sorted_counts)


def time_series(breaks: List[BreakRecord], freq: str = "day") -> Dict[str, int]:
    """
    按日/周/月统计断裂趋势

    Args:
        breaks: 断裂记录列表
        freq: 统计频率 "day" | "week" | "month"

    Returns:
        {时间周期: 数量} 字典
    """
    counts = defaultdict(int)
    for b in breaks:
        # 获取第一个有效时间
        t = None
        if b.prescription_record:
            t = b.prescription_record.prescription_time
        elif b.dispensing_record:
            t = b.dispensing_record.dispensing_time
        elif b.nursing_record:
            t = b.nursing_record.administration_time

        if t:
            if freq == "day":
                key = t.strftime("%Y-%m-%d")
            elif freq == "week":
                key = t.strftime("%Y-W%W")
            elif freq == "month":
                key = t.strftime("%Y-%m")
            counts[key] += 1

    return dict(sorted(counts.items(), key=lambda x: x[0]))


def generate_summary(breaks: List[BreakRecord]) -> Dict[str, Any]:
    """
    生成完整统计摘要

    Args:
        breaks: 断裂记录列表

    Returns:
        完整摘要字典
    """
    total = len(breaks)

    type_dist = count_by_type(breaks)
    dept_dist = count_by_department(breaks)
    drug_dist = count_by_drug(breaks, top_n=20)
    daily_series = time_series(breaks, freq="day")

    # 计算百分比
    type_pct = {k: round(v / total * 100, 1) if total > 0 else 0 for k, v in type_dist.items()}

    return {
        "total_breaks": total,
        "break_type_distribution": type_dist,
        "break_type_percentage": type_pct,
        "department_distribution": dept_dist,
        "drug_distribution": drug_dist,
        "time_series_daily": daily_series,
        "generated_at": datetime.now().isoformat()
    }


def format_summary_text(breaks: List[BreakRecord]) -> str:
    """生成文本格式的统计摘要"""
    summary = generate_summary(breaks)

    lines = [
        "=" * 50,
        "出院带药三源一致性Ledger - 统计摘要",
        "=" * 50,
        f"断裂记录总数: {summary['total_breaks']}",
        "",
        "断裂类型分布:",
    ]

    for btype, count in sorted(summary['break_type_distribution'].items(), key=lambda x: -x[1]):
        pct = summary['break_type_percentage'][btype]
        lines.append(f"  {btype}: {count} ({pct}%)")

    lines.append("")
    lines.append("科室分布 (Top 10):")

    sorted_depts = sorted(summary['department_distribution'].items(), key=lambda x: -x[1])[:10]
    for dept, count in sorted_depts:
        lines.append(f"  {dept}: {count}")

    lines.append("")
    lines.append("药品分布 (Top 10):")

    sorted_drugs = sorted(summary['drug_distribution'].items(), key=lambda x: -x[1])[:10]
    for drug, count in sorted_drugs:
        lines.append(f"  {drug}: {count}")

    lines.append("=" * 50)

    return "\n".join(lines)
