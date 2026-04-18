"""
时间序列分析模块 - 出院带药三源一致性Ledger
提供断裂时间分布分析功能，输出按小时/星期/科室的 heatmap 数据格式
"""

from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime

from .data_models import BreakRecord


def _get_break_time(break_record: BreakRecord) -> datetime:
    """
    获取断裂记录的时间字段

    Args:
        break_record: 断裂记录

    Returns:
        datetime 对象，若无时间则返回 epoch
    """
    if break_record.prescription_record:
        return break_record.prescription_record.prescription_time
    elif break_record.dispensing_record:
        return break_record.dispensing_record.dispensing_time
    elif break_record.nursing_record:
        return break_record.nursing_record.administration_time
    else:
        # 返回 epoch 时间作为fallback
        return datetime(1970, 1, 1)


def breaks_by_hour(breaks: List[BreakRecord]) -> Dict[int, int]:
    """
    按小时统计断裂分布（0-23小时）

    Args:
        breaks: 断裂记录列表

    Returns:
        {小时(0-23): 数量} 字典
    """
    hour_counts = defaultdict(int)
    for b in breaks:
        t = _get_break_time(b)
        hour_counts[t.hour] += 1

    # 确保所有24小时都存在
    result = {h: hour_counts.get(h, 0) for h in range(24)}
    return result


def breaks_by_weekday(breaks: List[BreakRecord]) -> Dict[str, int]:
    """
    按星期几统计断裂分布

    Args:
        breaks: 断裂记录列表

    Returns:
        {星期(周一至周日): 数量} 字典
    """
    weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    weekday_counts = defaultdict(int)

    for b in breaks:
        t = _get_break_time(b)
        weekday_counts[weekday_names[t.weekday()]] += 1

    return dict(weekday_counts)


def breaks_by_department_hour(breaks: List[BreakRecord]) -> Dict[str, Dict[int, int]]:
    """
    科室×小时矩阵（用于 ECharts heatmap）

    Args:
        breaks: 断裂记录列表

    Returns:
        {科室: {小时: 数量}} 嵌套字典
    """
    dept_hour_counts = defaultdict(lambda: defaultdict(int))

    for b in breaks:
        t = _get_break_time(b)
        dept = b.department or "未知科室"
        dept_hour_counts[dept][t.hour] += 1

    # 转换为普通字典
    result = {}
    for dept, hour_counts in dept_hour_counts.items():
        result[dept] = {h: hour_counts.get(h, 0) for h in range(24)}

    return result


def breaks_by_type_hour(breaks: List[BreakRecord]) -> Dict[str, Dict[int, int]]:
    """
    断裂类型×小时矩阵（用于 ECharts heatmap）

    Args:
        breaks: 断裂记录列表

    Returns:
        {断裂类型: {小时: 数量}} 嵌套字典
    """
    type_hour_counts = defaultdict(lambda: defaultdict(int))

    for b in breaks:
        t = _get_break_time(b)
        break_type = b.break_type.value
        type_hour_counts[break_type][t.hour] += 1

    # 转换为普通字典
    result = {}
    for btype, hour_counts in type_hour_counts.items():
        result[btype] = {h: hour_counts.get(h, 0) for h in range(24)}

    return result


def breaks_by_type_weekday(breaks: List[BreakRecord]) -> Dict[str, Dict[str, int]]:
    """
    断裂类型×星期矩阵（用于 ECharts heatmap）

    Args:
        breaks: 断裂记录列表

    Returns:
        {断裂类型: {星期: 数量}} 嵌套字典
    """
    weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    type_weekday_counts = defaultdict(lambda: defaultdict(int))

    for b in breaks:
        t = _get_break_time(b)
        break_type = b.break_type.value
        type_weekday_counts[break_type][weekday_names[t.weekday()]] += 1

    # 转换为普通字典
    result = {}
    for btype, weekday_counts in type_weekday_counts.items():
        result[btype] = {day: weekday_counts.get(day, 0) for day in weekday_names}

    return result


def format_heatmap_data(breaks: List[BreakRecord]) -> Dict[str, Any]:
    """
    格式化所有热力图数据，用于 ECharts 可视化

    Args:
        breaks: 断裂记录列表

    Returns:
        包含所有热力图数据的字典
    """
    return {
        "by_hour": breaks_by_hour(breaks),
        "by_weekday": breaks_by_weekday(breaks),
        "by_department_hour": breaks_by_department_hour(breaks),
        "by_type_hour": breaks_by_type_hour(breaks),
        "by_type_weekday": breaks_by_type_weekday(breaks),
    }


def format_echarts_hour_series(breaks: List[BreakRecord]) -> List[List[Any]]:
    """
    格式化小时数据为 ECharts 散点图/热力图格式

    Args:
        breaks: 断裂记录列表

    Returns:
        [[小时, 数量], ...] 格式的列表
    """
    hour_data = breaks_by_hour(breaks)
    return [[hour, count] for hour, count in sorted(hour_data.items())]


def format_echarts_department_hour(breaks: List[BreakRecord]) -> Dict[str, List[List[Any]]]:
    """
    格式化科室×小时数据为 ECharts heatmap 格式

    Args:
        breaks: 断裂记录列表

    Returns:
        {科室: [[小时, 数量], ...]} 格式的字典
    """
    dept_hour = breaks_by_department_hour(breaks)
    result = {}
    for dept, hour_counts in dept_hour.items():
        result[dept] = [[hour, count] for hour, count in sorted(hour_counts.items())]
    return result