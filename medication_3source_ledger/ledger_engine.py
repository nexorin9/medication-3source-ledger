"""
三源关联引擎 - 出院带药三源一致性Ledger
实现核心三源关联逻辑：以 patient_id + standardized_drug_name 为主键，以时间窗口为容差，关联三源记录
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from collections import defaultdict

from .data_models import (
    PrescriptionRecord,
    DispensingRecord,
    NursingRecord,
    BreakRecord,
    MedicationBreakType
)


def build_prescription_index(
    prescription_records: List[PrescriptionRecord]
) -> Dict[str, List[PrescriptionRecord]]:
    """
    以 patient_id+drug_name 为 key 构建处方索引

    Args:
        prescription_records: 处方记录列表

    Returns:
        以 (patient_id, drug_name) 为组合键的索引字典
    """
    index = defaultdict(list)
    for record in prescription_records:
        key = _make_key(record.patient_id, record.drug_name)
        index[key].append(record)
    return index


def build_dispensing_index(
    dispensing_records: List[DispensingRecord]
) -> Dict[str, List[DispensingRecord]]:
    """
    以 patient_id+drug_name 为 key 构建发药索引

    Args:
        dispensing_records: 发药记录列表

    Returns:
        以 (patient_id, drug_name) 为组合键的索引字典
    """
    index = defaultdict(list)
    for record in dispensing_records:
        key = _make_key(record.patient_id, record.drug_name)
        index[key].append(record)
    return index


def build_nursing_index(
    nursing_records: List[NursingRecord]
) -> Dict[str, List[NursingRecord]]:
    """
    以 patient_id+drug_name 为 key 构建护理执行索引

    Args:
        nursing_records: 护理执行记录列表

    Returns:
        以 (patient_id, drug_name) 为组合键的索引字典
    """
    index = defaultdict(list)
    for record in nursing_records:
        key = _make_key(record.patient_id, record.drug_name)
        index[key].append(record)
    return index


def _make_key(patient_id: str, drug_name: str) -> str:
    """生成组合键"""
    return f"{patient_id}|{drug_name}"


def _make_time_key(patient_id: str, drug_name: str, time_val: datetime) -> str:
    """生成带时间的组合键（用于时间窗口内匹配）"""
    return f"{patient_id}|{drug_name}|{time_val.timestamp()}"


def find_matching_records(
    prescription: PrescriptionRecord,
    dispensing_records: List[DispensingRecord],
    nursing_records: List[NursingRecord],
    time_window: timedelta
) -> Tuple[Optional[DispensingRecord], Optional[NursingRecord]]:
    """
    三源关联匹配：在时间窗口内查找匹配的处方对应的发药和执行记录

    Args:
        prescription: 处方记录
        dispensing_records: 该 patient_id+drug_name 下的所有发药记录
        nursing_records: 该 patient_id+drug_name 下的所有执行记录
        time_window: 时间窗口容差

    Returns:
        (匹配的的发药记录, 匹配的执行记录) 元组，若无匹配则为 None
    """
    dispensing_match = None
    nursing_match = None

    # 在发药记录中查找时间窗口内的匹配
    for dispensing in dispensing_records:
        # 发药时间应在处方时间之后、处方时间+时间窗口之前
        if prescription.prescription_time <= dispensing.dispensing_time <= prescription.prescription_time + time_window:
            dispensing_match = dispensing
            break

    # 在执行记录中查找时间窗口内的匹配
    for nursing in nursing_records:
        # 执行时间应在发药时间之后、处方时间+时间窗口之前
        if prescription.prescription_time <= nursing.administration_time <= prescription.prescription_time + time_window:
            nursing_match = nursing
            break

    return dispensing_match, nursing_match


def find_dispensing_for_prescription(
    prescription: PrescriptionRecord,
    dispensing_records: List[DispensingRecord],
    time_window: timedelta
) -> Optional[DispensingRecord]:
    """
    查找与处方匹配的发药记录

    Args:
        prescription: 处方记录
        dispensing_records: 发药记录列表
        time_window: 时间窗口容差

    Returns:
        匹配的发药记录，若无则返回 None
    """
    for dispensing in dispensing_records:
        if prescription.prescription_time <= dispensing.dispensing_time <= prescription.prescription_time + time_window:
            return dispensing
    return None


def find_nursing_for_dispensing(
    dispensing: DispensingRecord,
    nursing_records: List[NursingRecord],
    time_window: timedelta
) -> Optional[NursingRecord]:
    """
    查找与发药记录匹配的执行记录

    Args:
        dispensing: 发药记录
        nursing_records: 执行记录列表
        time_window: 时间窗口容差

    Returns:
        匹配的执行记录，若无则返回 None
    """
    for nursing in nursing_records:
        if dispensing.dispensing_time <= nursing.administration_time <= dispensing.dispensing_time + time_window:
            return nursing
    return None


def detect_all_breaks(
    prescriptions: List[PrescriptionRecord],
    dispensings: List[DispensingRecord],
    nursings: List[NursingRecord],
    time_window_minutes: int = 30
) -> List[BreakRecord]:
    """
    枚举所有断裂记录，检测五种断裂模式

    Args:
        prescriptions: 处方记录列表
        dispensings: 发药记录列表
        nursings: 护理执行记录列表
        time_window_minutes: 时间窗口分钟数

    Returns:
        BreakRecord 列表
    """
    time_window = timedelta(minutes=time_window_minutes)

    # 构建索引
    prescription_index = build_prescription_index(prescriptions)
    dispensing_index = build_dispensing_index(dispensings)
    nursing_index = build_nursing_index(nursings)

    all_keys = set(prescription_index.keys()) | set(dispensing_index.keys()) | set(nursing_index.keys())

    breaks = []

    # 检测断裂模式 A：开了方未发药
    breaks.extend(detect_prescribed_not_dispensed(prescription_index, dispensing_index, time_window))

    # 检测断裂模式 B：发了药未执行
    breaks.extend(detect_dispensed_not_administered(dispensing_index, nursing_index, time_window))

    # 检测断裂模式 C：数量不匹配
    breaks.extend(detect_quantity_mismatch(dispensing_index, nursing_index, time_window))

    # 检测断裂模式 D：时间窗口超限
    breaks.extend(detect_time_window_exceeded(prescription_index, nursing_index))

    # 检测断裂模式 E：规格不匹配
    breaks.extend(detect_spec_mismatch(prescription_index, dispensing_index))

    return breaks


def detect_prescribed_not_dispensed(
    prescription_index: Dict[str, List[PrescriptionRecord]],
    dispensing_index: Dict[str, List[DispensingRecord]],
    time_window: timedelta
) -> List[BreakRecord]:
    """
    检测「开了方未发药」的断裂记录

    Args:
        prescription_index: 处方索引
        dispensing_index: 发药索引
        time_window: 时间窗口容差

    Returns:
        PRESCRIBED_NOT_DISPENSED 类型的断裂记录列表
    """
    breaks = []

    for key, prescription_records in prescription_index.items():
        dispensing_records = dispensing_index.get(key, [])

        for prescription in prescription_records:
            # 查找时间窗口内是否有匹配的发药记录
            match = find_dispensing_for_prescription(prescription, dispensing_records, time_window)
            if match is None:
                break_record = BreakRecord(
                    break_type=MedicationBreakType.PRESCRIBED_NOT_DISPENSED,
                    patient_id=prescription.patient_id,
                    drug_name=prescription.drug_name,
                    prescription_record=prescription,
                    dispensing_record=None,
                    nursing_record=None,
                    description=(
                        f"处方时间：{prescription.prescription_time.strftime('%Y-%m-%d %H:%M')}，"
                        f"药品：{prescription.drug_name}，"
                        f"剂量：{prescription.dosage}，"
                        f"频率：{prescription.frequency}，"
                        f"科室：{prescription.department or '未知'}，"
                        f"开方医生：{prescription.doctor}"
                    ),
                    suggested_action="联系药房核查，确认是否已发药或处方需要撤回",
                    department=prescription.department
                )
                breaks.append(break_record)

    return breaks


def detect_dispensed_not_administered(
    dispensing_index: Dict[str, List[DispensingRecord]],
    nursing_index: Dict[str, List[NursingRecord]],
    time_window: timedelta
) -> List[BreakRecord]:
    """
    检测「发了药未执行」的断裂记录

    Args:
        dispensing_index: 发药索引
        nursing_index: 护理执行索引
        time_window: 时间窗口容差

    Returns:
        DISPENSED_NOT_ADMINISTERED 类型的断裂记录列表
    """
    breaks = []

    for key, dispensing_records in dispensing_index.items():
        nursing_records = nursing_index.get(key, [])

        for dispensing in dispensing_records:
            # 查找时间窗口内是否有匹配的执行记录
            match = find_nursing_for_dispensing(dispensing, nursing_records, time_window)
            if match is None:
                break_record = BreakRecord(
                    break_type=MedicationBreakType.DISPENSED_NOT_ADMINISTERED,
                    patient_id=dispensing.patient_id,
                    drug_name=dispensing.drug_name,
                    prescription_record=None,
                    dispensing_record=dispensing,
                    nursing_record=None,
                    description=(
                        f"发药时间：{dispensing.dispensing_time.strftime('%Y-%m-%d %H:%M')}，"
                        f"药品：{dispensing.drug_name}，"
                        f"数量：{dispensing.quantity}，"
                        f"科室：{dispensing.department or '未知'}，"
                        f"药师：{dispensing.pharmacist}"
                    ),
                    suggested_action="联系护理部核查，确认药品是否已执行或需要补执行",
                    department=dispensing.department
                )
                breaks.append(break_record)

    return breaks


def detect_quantity_mismatch(
    dispensing_index: Dict[str, List[DispensingRecord]],
    nursing_index: Dict[str, List[NursingRecord]],
    time_window: timedelta,
    tolerance: float = 2.0,
    tolerance_percent: float = 0.1
) -> List[BreakRecord]:
    """
    检测「发药数量与执行数量不匹配」的断裂记录

    Args:
        dispensing_index: 发药索引
        nursing_index: 护理执行索引
        time_window: 时间窗口容差
        tolerance: 绝对容差（片/粒等单位）
        tolerance_percent: 相对容差百分比

    Returns:
        QUANTITY_MISMATCH 类型的断裂记录列表
    """
    breaks = []

    for key, dispensing_records in dispensing_index.items():
        nursing_records = nursing_index.get(key, [])

        if not nursing_records:
            continue

        for dispensing in dispensing_records:
            # 查找时间窗口内匹配的执行记录
            nursing_match = find_nursing_for_dispensing(dispensing, nursing_records, time_window)
            if nursing_match is None:
                continue

            # 比较数量
            dispensed = dispensing.quantity
            administered = nursing_match.dosage

            diff = abs(dispensed - administered)
            threshold = max(tolerance, dispensed * tolerance_percent)

            if diff > threshold:
                break_record = BreakRecord(
                    break_type=MedicationBreakType.QUANTITY_MISMATCH,
                    patient_id=dispensing.patient_id,
                    drug_name=dispensing.drug_name,
                    prescription_record=None,
                    dispensing_record=dispensing,
                    nursing_record=nursing_match,
                    description=(
                        f"发药时间：{dispensing.dispensing_time.strftime('%Y-%m-%d %H:%M')}，"
                        f"发药数量：{dispensed}，"
                        f"执行剂量：{administered}，"
                        f"差异：{diff}，"
                        f"科室：{dispensing.department or '未知'}"
                    ),
                    suggested_action=f"核对发药数量与执行剂量，确认是否存在漏发或计量错误",
                    department=dispensing.department
                )
                breaks.append(break_record)

    return breaks


def detect_time_window_exceeded(
    prescription_index: Dict[str, List[PrescriptionRecord]],
    nursing_index: Dict[str, List[NursingRecord]],
    exceed_multiplier: float = 1.5
) -> List[BreakRecord]:
    """
    检测「执行时间超过处方要求时间窗口」的断裂记录

    Args:
        prescription_index: 处方索引
        nursing_index: 护理执行索引
        exceed_multiplier: 超限倍数（超过 frequency 指定间隔的 1.5 倍则判定为超限）

    Returns:
        TIME_WINDOW_EXCEEDED 类型的断裂记录列表
    """
    breaks = []
    frequency_map = {
        "q8h": 8,
        "q12h": 12,
        "qid": 6,
        "tid": 8,
        "bid": 12,
        "qd": 24,
    }

    for key, nursing_records in nursing_index.items():
        prescription_records = prescription_index.get(key, [])
        if not prescription_records:
            continue

        prescription = prescription_records[0]

        for i in range(len(nursing_records)):
            for j in range(i + 1, len(nursing_records)):
                curr = nursing_records[i]
                next_rec = nursing_records[j]

                interval_hours = (next_rec.administration_time - curr.administration_time).total_seconds() / 3600

                # 解析期望间隔
                frequency = prescription.frequency.lower() if prescription.frequency else ""
                expected_hours = 8  # 默认8小时

                for freq_key, hours in frequency_map.items():
                    if freq_key in frequency:
                        expected_hours = hours
                        break

                if interval_hours > expected_hours * exceed_multiplier:
                    break_record = BreakRecord(
                        break_type=MedicationBreakType.TIME_WINDOW_EXCEEDED,
                        patient_id=curr.patient_id,
                        drug_name=curr.drug_name,
                        prescription_record=prescription,
                        dispensing_record=None,
                        nursing_record=next_rec,
                        description=(
                            f"期望间隔：{expected_hours}小时，"
                            f"实际间隔：{interval_hours:.1f}小时，"
                            f"超限程度：{(interval_hours / (expected_hours * exceed_multiplier) - 1) * 100:.0f}%超限，"
                            f"科室：{curr.department or '未知'}"
                        ),
                        suggested_action=f"核对患者用药记录，确认是否存在漏服或延迟执行",
                        department=curr.department
                    )
                    breaks.append(break_record)

    return breaks


def detect_spec_mismatch(
    prescription_index: Dict[str, List[PrescriptionRecord]],
    dispensing_index: Dict[str, List[DispensingRecord]],
    time_window: Optional[timedelta] = None
) -> List[BreakRecord]:
    """
    检测「处方规格与发药规格不一致」的断裂记录

    Args:
        prescription_index: 处方索引
        dispensing_index: 发药索引
        time_window: 时间窗口容差（可选）

    Returns:
        SPEC_MISMATCH 类型的断裂记录列表
    """
    breaks = []

    # 重量单位（可相互转换）
    WEIGHT_UNITS = {"g", "mg", "ug", "μg", "ml"}
    # 计数单位（片、粒、袋等，不可与重量转换）
    COUNT_UNITS = {"片", "粒", "袋", "瓶", "unit", "iu"}

    def _is_weight_unit(unit: Optional[str]) -> bool:
        """判断是否为重量单位"""
        if unit is None:
            return False
        return unit.lower() in WEIGHT_UNITS

    def _is_count_unit(unit: Optional[str]) -> bool:
        """判断是否为计数单位"""
        if unit is None:
            return False
        return unit.lower() in COUNT_UNITS

    def _parse_dosage_with_unit(dosage_str: str, unit_str: Optional[str] = None) -> Tuple[Optional[float], Optional[str]]:
        """解析剂量值和单位"""
        val = _extract_number(dosage_str)
        if val is None:
            return None, None
        # 从 dosage_str 中提取单位后缀
        unit_from_str = _extract_unit(dosage_str)
        unit = unit_str or unit_from_str
        return val, unit

    def _extract_unit(s: str) -> Optional[str]:
        """从字符串中提取单位"""
        import re
        # 匹配常见单位后缀
        match = re.search(r'(g|mg|ml|ug|μg|iu|unit|片|粒|袋|瓶)', str(s).lower())
        if match:
            return match.group()
        return None

    for key, prescription_records in prescription_index.items():
        dispensing_records = dispensing_index.get(key, [])

        for prescription in prescription_records:
            for dispensing in dispensing_records:
                # 如果指定了时间窗口，检查时间是否在窗口内
                if time_window is not None:
                    if not (prescription.prescription_time <= dispensing.dispensing_time
                            <= prescription.prescription_time + time_window):
                        continue

                # 解析处方剂量和单位
                rx_val, rx_unit = _parse_dosage_with_unit(prescription.dosage, prescription.unit)

                # 解析发药数量和单位
                disp_val = dispensing.quantity
                disp_unit = dispensing.unit

                # 如果处方有剂量信息
                if rx_val is not None and rx_unit is not None:
                    # 只有当单位类型相同时才比较（重量 vs 重量，计数 vs 计数）
                    # 重量单位和计数单位之间不能直接比较（g vs 片）
                    if _is_weight_unit(rx_unit) and _is_count_unit(disp_unit):
                        # 处方是重量单位，发药是计数单位，无法比较，跳过
                        continue
                    if _is_count_unit(rx_unit) and _is_weight_unit(disp_unit):
                        # 处方是计数单位，发药是重量单位，无法比较，跳过
                        continue
                    if _is_count_unit(rx_unit) and _is_count_unit(disp_unit):
                        # 两者都是计数单位，但计量含义不同（每片含量 vs 发药数量），不比较
                        continue
                    # 两者都是重量单位，直接比较数值
                    if abs(rx_val - disp_val) > rx_val * 0.1:  # 10% 误差
                        break_record = BreakRecord(
                            break_type=MedicationBreakType.SPEC_MISMATCH,
                            patient_id=prescription.patient_id,
                            drug_name=prescription.drug_name,
                            prescription_record=prescription,
                            dispensing_record=dispensing,
                            nursing_record=None,
                            description=(
                                f"处方规格：{prescription.dosage}（{rx_unit}），"
                                f"发药规格：{dispensing.quantity}{disp_unit or '未知'}，"
                                f"科室：{prescription.department or dispensing.department or '未知'}"
                            ),
                            suggested_action="核对处方与发药规格，确认是否存在规格错误或单位混淆",
                            department=prescription.department or dispensing.department
                        )
                        breaks.append(break_record)

    return breaks


def _extract_number(s: str) -> Optional[float]:
    """从字符串中提取数值"""
    import re
    match = re.search(r'[\d.]+', str(s))
    if match:
        try:
            return float(match.group())
        except ValueError:
            return None
    return None


def _extract_unit(s: str) -> Optional[str]:
    """从字符串中提取单位"""
    import re
    match = re.search(r'(g|mg|ml|ug|μg|iu|unit|片|粒|袋)', str(s).lower())
    if match:
        return match.group()
    return None