"""
Web服务模块 - 出院带药三源一致性Ledger
使用 Flask 实现 Web 服务，提供文件上传三源数据、显示Ledger表格、统计图表
"""

import os
import json
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from flask import Flask, request, render_template, jsonify, send_file

from .config_loader import load_config
from .data_standardizer import load_prescription_data, load_dispensing_data, load_nursing_data
from .ledger_engine import detect_all_breaks
from .stats_summary import generate_summary, count_by_type, count_by_department, count_by_drug
from .data_models import BreakRecord

# Get the project root directory (parent of src/)
PROJECT_ROOT = Path(__file__).parent.parent

app = Flask(__name__,
            template_folder=str(PROJECT_ROOT / "templates"),
            static_folder=str(PROJECT_ROOT / "static") if (PROJECT_ROOT / "static").exists() else None)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['TEMP_DIR'] = tempfile.gettempdir()

# Store breaks in memory for the session
_session_breaks: List[BreakRecord] = []
_session_data: Dict[str, Any] = {}


@app.route('/')
def index():
    """首页，提供三源文件上传表单"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload():
    """接收三源CSV/Excel文件，进行分析并存储结果"""
    global _session_breaks, _session_data

    # 获取上传的文件
    prescription_file = request.files.get('prescription')
    dispensing_file = request.files.get('dispensing')
    nursing_file = request.files.get('nursing')

    # 验证文件
    if not all([prescription_file, dispensing_file, nursing_file]):
        return jsonify({"error": "请上传所有三个文件（处方、发药、执行）"}), 400

    # 保存文件到临时目录
    temp_dir = Path(app.config['TEMP_DIR']) / "medication_ledger"
    temp_dir.mkdir(exist_ok=True)

    prescription_path = temp_dir / f"prescription_{datetime.now().timestamp()}.csv"
    dispensing_path = temp_dir / f"dispensing_{datetime.now().timestamp()}.csv"
    nursing_path = temp_dir / f"nursing_{datetime.now().timestamp()}.csv"

    try:
        prescription_file.save(prescription_path)
        dispensing_file.save(dispensing_path)
        nursing_file.save(nursing_path)

        # 加载配置
        config = load_config()
        time_window = config.get("time_window_minutes", 30)

        # 加载数据
        prescriptions = load_prescription_data(str(prescription_path), config)
        dispensings = load_dispensing_data(str(dispensing_path), config)
        nursings = load_nursing_data(str(nursing_path), config)

        # 检测断裂
        breaks = detect_all_breaks(prescriptions, dispensings, nursings, time_window)

        # 存储结果
        _session_breaks = breaks
        _session_data = {
            "prescription_count": len(prescriptions),
            "dispensing_count": len(dispensings),
            "nursing_count": len(nursings),
            "break_count": len(breaks),
            "breakdown": {
                "prescribed_not_dispensed": sum(1 for b in breaks if b.break_type.value == "开了方未发药"),
                "dispensed_not_administered": sum(1 for b in breaks if b.break_type.value == "发了药未执行"),
                "quantity_mismatch": sum(1 for b in breaks if b.break_type.value == "数量不匹配"),
                "time_window_exceeded": sum(1 for b in breaks if b.break_type.value == "时间窗口超限"),
                "spec_mismatch": sum(1 for b in breaks if b.break_type.value == "规格不匹配"),
            }
        }

        return jsonify({
            "success": True,
            "message": f"分析完成，共检测到 {len(breaks)} 条断裂记录",
            "data": _session_data
        })

    except Exception as e:
        return jsonify({"error": f"分析失败: {str(e)}"}), 500

    finally:
        # 清理临时文件
        for path in [prescription_path, dispensing_path, nursing_path]:
            if path.exists():
                path.unlink()


@app.route('/ledger')
def ledger():
    """显示Ledger表格（支持排序、筛选）"""
    if not _session_breaks:
        return render_template('ledger.html',
                               breaks=[],
                               summary={},
                               break_types=[],
                               departments=[],
                               drugs=[],
                               current_filters={'break_type': '', 'department': '', 'drug': ''},
                               sort_by='break_type',
                               sort_order='asc')

    # 获取筛选参数
    break_type_filter = request.args.get('break_type', '')
    department_filter = request.args.get('department', '')
    drug_filter = request.args.get('drug', '')
    sort_by = request.args.get('sort_by', 'break_type')
    sort_order = request.args.get('sort_order', 'asc')

    # 筛选
    filtered_breaks = _session_breaks.copy()

    if break_type_filter:
        filtered_breaks = [b for b in filtered_breaks if b.break_type.value == break_type_filter]

    if department_filter:
        filtered_breaks = [b for b in filtered_breaks if b.department == department_filter]

    if drug_filter:
        filtered_breaks = [b for b in filtered_breaks if drug_filter.lower() in b.drug_name.lower()]

    # 排序
    reverse = sort_order == 'desc'
    if sort_by == 'break_type':
        filtered_breaks.sort(key=lambda b: b.break_type.value, reverse=reverse)
    elif sort_by == 'patient_id':
        filtered_breaks.sort(key=lambda b: b.patient_id, reverse=reverse)
    elif sort_by == 'drug_name':
        filtered_breaks.sort(key=lambda b: b.drug_name, reverse=reverse)
    elif sort_by == 'department':
        filtered_breaks.sort(key=lambda b: b.department or '', reverse=reverse)
    elif sort_by == 'prescription_time':
        filtered_breaks.sort(
            key=lambda b: b.prescription_record.prescription_time if b.prescription_record else datetime.min,
            reverse=reverse
        )

    # 生成摘要
    summary = generate_summary(_session_breaks)

    # 获取所有可用的筛选选项
    all_break_types = list(set(b.break_type.value for b in _session_breaks))
    all_departments = list(set(b.department for b in _session_breaks if b.department))
    all_drugs = list(set(b.drug_name for b in _session_breaks))

    # Convert breaks to dicts for JSON serialization
    breaks_dicts = [b.to_dict() for b in filtered_breaks]

    return render_template('ledger.html',
                           breaks=breaks_dicts,
                           summary=summary,
                           break_types=sorted(all_break_types),
                           departments=sorted(all_departments),
                           drugs=sorted(all_drugs),
                           current_filters={
                               'break_type': break_type_filter,
                               'department': department_filter,
                               'drug': drug_filter
                           },
                           sort_by=sort_by,
                           sort_order=sort_order)


@app.route('/stats')
def stats():
    """显示统计图表"""
    if not _session_breaks:
        return render_template('stats.html', summary={}, by_type={}, by_department={}, by_drug={})

    summary = generate_summary(_session_breaks)
    by_type = count_by_type(_session_breaks)
    by_department = count_by_department(_session_breaks)
    by_drug = count_by_drug(_session_breaks)

    return render_template('stats.html',
                           summary=summary,
                           by_type=by_type,
                           by_department=by_department,
                           by_drug=by_drug)


@app.route('/api/breaks')
def api_breaks():
    """返回JSON格式的breaks数据"""
    if not _session_breaks:
        return jsonify([])

    breaks_data = [b.to_dict() for b in _session_breaks]
    return jsonify(breaks_data)


@app.route('/api/summary')
def api_summary():
    """返回JSON格式的统计摘要"""
    if not _session_breaks:
        return jsonify({})

    summary = generate_summary(_session_breaks)
    return jsonify(summary)


@app.route('/api/stats/by_type')
def api_stats_by_type():
    """返回按断裂类型统计的数据"""
    if not _session_breaks:
        return jsonify({})

    by_type = count_by_type(_session_breaks)
    return jsonify(by_type)


@app.route('/api/stats/by_department')
def api_stats_by_department():
    """返回按科室统计的数据"""
    if not _session_breaks:
        return jsonify({})

    by_department = count_by_department(_session_breaks)
    return jsonify(by_department)


@app.route('/api/stats/by_drug')
def api_stats_by_drug():
    """返回按药品统计的数据"""
    if not _session_breaks:
        return jsonify({})

    by_drug = count_by_drug(_session_breaks)
    return jsonify(by_drug)


def create_app():
    """创建并配置 Flask 应用"""
    return app


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)