"""
Ledger 格式化器 - 出院带药三源一致性Ledger
负责将断裂记录格式化为 CLI 表格和 HTML 页面
"""

from typing import List, Dict, Any
from collections import defaultdict

from tabulate import tabulate

from .data_models import BreakRecord, MedicationBreakType


def format_ledger_cli(breaks: List[BreakRecord]) -> str:
    """
    使用 tabulate 输出格式化 CLI 表格

    Args:
        breaks: 断裂记录列表

    Returns:
        格式化的表格字符串
    """
    if not breaks:
        return "未检测到任何断裂记录"

    headers = ["断裂类型", "患者ID", "药品名称", "科室", "处方时间", "描述", "建议操作"]
    rows = []
    for b in breaks:
        prescription_time = ""
        if b.prescription_record:
            prescription_time = b.prescription_record.prescription_time.strftime("%Y-%m-%d %H:%M")
        rows.append([
            b.break_type.value,
            b.patient_id,
            b.drug_name,
            b.department or "未知",
            prescription_time,
            b.description[:50] + "..." if len(b.description) > 50 else b.description,
            b.suggested_action
        ])

    return tabulate(rows, headers=headers, tablefmt="grid")


def group_by_department(breaks: List[BreakRecord]) -> Dict[str, List[BreakRecord]]:
    """
    按科室分组统计断裂记录

    Args:
        breaks: 断裂记录列表

    Returns:
        按科室分组的字典
    """
    grouped = defaultdict(list)
    for b in breaks:
        dept = b.department or "未知科室"
        grouped[dept].append(b)
    return dict(grouped)


def group_by_drug(breaks: List[BreakRecord]) -> Dict[str, List[BreakRecord]]:
    """
    按药品分组统计断裂记录

    Args:
        breaks: 断裂记录列表

    Returns:
        按药品分组的字典
    """
    grouped = defaultdict(list)
    for b in breaks:
        grouped[b.drug_name].append(b)
    return dict(grouped)


def format_ledger_html(breaks: List[BreakRecord]) -> str:
    """
    生成 Bootstrap 表格 HTML（可排序）

    Args:
        breaks: 断裂记录列表

    Returns:
        HTML 表格字符串
    """
    if not breaks:
        return "<p class='text-muted'>未检测到任何断裂记录</p>"

    html = """
    <table class="table table-striped table-hover table-sm" id="ledgerTable">
      <thead class="table-dark">
        <tr>
          <th data-sort="break_type">断裂类型</th>
          <th data-sort="patient_id">患者ID</th>
          <th data-sort="drug_name">药品名称</th>
          <th data-sort="department">科室</th>
          <th data-sort="prescription_time">处方时间</th>
          <th>描述</th>
          <th>建议操作</th>
        </tr>
      </thead>
      <tbody>
    """

    for b in breaks:
        prescription_time = ""
        if b.prescription_record:
            prescription_time = b.prescription_record.prescription_time.strftime("%Y-%m-%d %H:%M")

        # 转义 HTML 特殊字符
        description = _escape_html(b.description)
        suggested_action = _escape_html(b.suggested_action)

        html += f"""
        <tr>
          <td><span class="badge bg-warning">{_escape_html(b.break_type.value)}</span></td>
          <td>{_escape_html(b.patient_id)}</td>
          <td>{_escape_html(b.drug_name)}</td>
          <td>{_escape_html(b.department or '未知')}</td>
          <td>{prescription_time}</td>
          <td><small class="text-muted" title="{description}">{description[:30]}...</small></td>
          <td><small>{suggested_action}</small></td>
        </tr>
        """

    html += """
      </tbody>
    </table>
    """
    return html


def _escape_html(text: str) -> str:
    """转义 HTML 特殊字符"""
    if not text:
        return ""
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#39;"))


def format_summary_html(breaks: List[BreakRecord]) -> str:
    """生成统计摘要 HTML"""
    if not breaks:
        return "<p class='text-muted'>无数据</p>"

    # 按类型统计
    type_count = defaultdict(int)
    for b in breaks:
        type_count[b.break_type.value] += 1

    # 按科室统计
    dept_count = defaultdict(int)
    for b in breaks:
        dept_count[b.department or "未知"] += 1

    html = "<div class='row'>"

    # 类型分布
    html += "<div class='col-md-6'><h5>断裂类型分布</h5><ul class='list-group'>"
    for btype, count in sorted(type_count.items(), key=lambda x: -x[1]):
        html += f"<li class='list-group-item d-flex justify-content-between align-items-center'>{btype}<span class='badge bg-primary rounded-pill'>{count}</span></li>"
    html += "</ul></div>"

    # 科室分布
    html += "<div class='col-md-6'><h5>科室分布</h5><ul class='list-group'>"
    for dept, count in sorted(dept_count.items(), key=lambda x: -x[1])[:10]:
        html += f"<li class='list-group-item d-flex justify-content-between align-items-center'>{dept}<span class='badge bg-success rounded-pill'>{count}</span></li>"
    html += "</ul></div>"

    html += "</div>"
    return html
