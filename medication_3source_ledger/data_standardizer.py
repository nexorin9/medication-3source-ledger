"""
数据标准化模块 - 出院带药三源一致性Ledger
实现三源数据的加载、字段映射、药品名称归一化和时间格式统一
"""

import pandas as pd
from datetime import datetime
from typing import List, Optional, Dict, Any
import os

from .data_models import PrescriptionRecord, DispensingRecord, NursingRecord


def standardize_time(time_val: Any) -> Optional[datetime]:
    """
    统一将时间值转换为 datetime 对象

    Args:
        time_val: 时间值，可以是字符串、datetime、pandas.Timestamp 等

    Returns:
        datetime 对象，转换失败返回 None
    """
    if time_val is None or (isinstance(time_val, str) and not time_val.strip()):
        return None

    if isinstance(time_val, datetime):
        return time_val

    if isinstance(time_val, pd.Timestamp):
        return time_val.to_pydatetime()

    # 尝试多种时间格式
    time_formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H",
        "%Y-%m-%d",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
        "%Y/%m/%d",
        "%Y%m%d %H:%M:%S",
        "%Y%m%d",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y",
    ]

    if isinstance(time_val, str):
        for fmt in time_formats:
            try:
                return datetime.strptime(time_val.strip(), fmt)
            except ValueError:
                continue

    # 尝试 pandas 自动解析
    try:
        return pd.to_datetime(time_val).to_pydatetime()
    except Exception:
        return None


def standardize_drug_name(drug_name: str, mapping_df: Optional[pd.DataFrame] = None) -> str:
    """
    基于通用名映射表归一化药品名称

    Args:
        drug_name: 原始药品名称
        mapping_df: 映射表 DataFrame，包含 standard_name 和 alias_names 列

    Returns:
        归一化后的通用名，若未找到匹配则返回原名称
    """
    if not drug_name or (isinstance(drug_name, str) and not drug_name.strip()):
        return ""

    drug_name = str(drug_name).strip()

    if mapping_df is None or mapping_df.empty:
        return drug_name

    # 遍历映射表，查找匹配
    for _, row in mapping_df.iterrows():
        alias_names = str(row.get("alias_names", ""))
        standard_name = str(row.get("standard_name", ""))

        # 检查是否匹配别名或标准名
        aliases = [a.strip() for a in alias_names.split(",") if a.strip()]
        aliases.append(standard_name)

        for alias in aliases:
            if alias and drug_name == alias:
                return standard_name

        # 模糊匹配：药品名称包含别名
        for alias in aliases:
            if alias and alias in drug_name:
                return standard_name

    return drug_name


def _read_file_to_dataframe(file_path: str) -> pd.DataFrame:
    """
    读取 CSV 或 Excel 文件为 DataFrame

    Args:
        file_path: 文件路径

    Returns:
        DataFrame 对象

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 不支持的文件格式
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"数据文件不存在: {file_path}")

    file_ext = os.path.splitext(file_path)[1].lower()

    if file_ext in [".csv"]:
        return pd.read_csv(file_path)
    elif file_ext in [".xlsx", ".xls", ".excel"]:
        return pd.read_excel(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {file_ext}，仅支持 CSV 和 Excel")


def _map_fields(df: pd.DataFrame, field_mapping: Dict[str, str]) -> pd.DataFrame:
    """
    根据字段映射表重命名 DataFrame 的列

    Args:
        df: 原始 DataFrame
        field_mapping: 字段映射字典，格式为 {目标字段名: 源字段名}

    Returns:
        重命名后的 DataFrame
    """
    if not field_mapping:
        return df

    # 反转映射：源字段名 -> 目标字段名
    reverse_mapping = {v: k for k, v in field_mapping.items()}

    # 重命名存在的列
    columns_to_rename = {col: reverse_mapping[col] for col in df.columns if col in reverse_mapping}

    if columns_to_rename:
        return df.rename(columns=columns_to_rename)

    return df


def _safe_get_field(df: pd.DataFrame, field_name: str, default: Any = None) -> Any:
    """安全获取 DataFrame 或 Series 的字段值"""
    # 处理 DataFrame
    if hasattr(df, 'columns'):
        if field_name not in df.columns:
            return default
        return df[field_name]
    # 处理 Series
    else:
        if field_name not in df.index:
            return default
        return df[field_name]


def load_prescription_data(
    file_path: str,
    config: Dict[str, Any]
) -> List[PrescriptionRecord]:
    """
    读取处方数据文件，映射字段，返回标准化 PrescriptionRecord 列表

    Args:
        file_path: 处方数据文件路径（CSV 或 Excel）
        config: 配置字典，包含 his_field_mapping 等

    Returns:
        PrescriptionRecord 列表
    """
    # 读取文件
    df = _read_file_to_dataframe(file_path)

    # 获取字段映射
    field_mapping = config.get("his_field_mapping", {})
    df = _map_fields(df, field_mapping)

    # 获取药品名称映射表
    drug_mapping_file = config.get("drug_name_mapping_file", "data/drug_name_mapping.csv")
    drug_mapping_df = None
    if os.path.exists(drug_mapping_file):
        try:
            drug_mapping_df = pd.read_csv(drug_mapping_file)
        except Exception:
            pass

    records = []

    for _, row in df.iterrows():
        # 提取字段
        patient_id = _safe_get_field(row, "patient_id", "")
        prescription_time = standardize_time(_safe_get_field(row, "prescription_time"))
        drug_name_raw = _safe_get_field(row, "drug_name", "")
        dosage = _safe_get_field(row, "dosage", "")
        frequency = _safe_get_field(row, "frequency", "")
        route = _safe_get_field(row, "route", "")
        doctor = _safe_get_field(row, "doctor", "")
        prescription_id = _safe_get_field(row, "prescription_id", "")
        department = _safe_get_field(row, "department")
        unit = _safe_get_field(row, "unit")

        # 跳过无效记录
        if not patient_id or not prescription_time:
            continue

        # 归一化药品名称
        drug_name = standardize_drug_name(drug_name_raw, drug_mapping_df)

        record = PrescriptionRecord(
            patient_id=str(patient_id),
            prescription_time=prescription_time,
            drug_name=drug_name,
            dosage=str(dosage) if dosage else "",
            frequency=str(frequency) if frequency else "",
            route=str(route) if route else "",
            doctor=str(doctor) if doctor else "",
            prescription_id=str(prescription_id) if prescription_id else "",
            department=str(department) if department else None,
            unit=str(unit) if unit else None
        )
        records.append(record)

    return records


def load_dispensing_data(
    file_path: str,
    config: Dict[str, Any]
) -> List[DispensingRecord]:
    """
    读取发药数据文件，映射字段，返回标准化 DispensingRecord 列表

    Args:
        file_path: 发药数据文件路径（CSV 或 Excel）
        config: 配置字典，包含 pharmacy_field_mapping 等

    Returns:
        DispensingRecord 列表
    """
    # 读取文件
    df = _read_file_to_dataframe(file_path)

    # 获取字段映射
    field_mapping = config.get("pharmacy_field_mapping", {})
    df = _map_fields(df, field_mapping)

    # 获取药品名称映射表
    drug_mapping_file = config.get("drug_name_mapping_file", "data/drug_name_mapping.csv")
    drug_mapping_df = None
    if os.path.exists(drug_mapping_file):
        try:
            drug_mapping_df = pd.read_csv(drug_mapping_file)
        except Exception:
            pass

    records = []

    for _, row in df.iterrows():
        # 提取字段
        patient_id = _safe_get_field(row, "patient_id", "")
        dispensing_time = standardize_time(_safe_get_field(row, "dispensing_time"))
        drug_name_raw = _safe_get_field(row, "drug_name", "")
        quantity = _safe_get_field(row, "quantity", 0)
        pharmacist = _safe_get_field(row, "pharmacist", "")
        prescription_id_ref = _safe_get_field(row, "prescription_id_ref", "")
        department = _safe_get_field(row, "department")
        unit = _safe_get_field(row, "unit")

        # 跳过无效记录
        if not patient_id or not dispensing_time:
            continue

        # 归一化药品名称
        drug_name = standardize_drug_name(drug_name_raw, drug_mapping_df)

        # 转换数量为浮点数
        try:
            quantity = float(quantity)
        except (ValueError, TypeError):
            quantity = 0.0

        record = DispensingRecord(
            patient_id=str(patient_id),
            dispensing_time=dispensing_time,
            drug_name=drug_name,
            quantity=quantity,
            pharmacist=str(pharmacist) if pharmacist else "",
            prescription_id_ref=str(prescription_id_ref) if prescription_id_ref else "",
            department=str(department) if department else None,
            unit=str(unit) if unit else None
        )
        records.append(record)

    return records


def load_nursing_data(
    file_path: str,
    config: Dict[str, Any]
) -> List[NursingRecord]:
    """
    读取护理执行数据文件，映射字段，返回标准化 NursingRecord 列表

    Args:
        file_path: 护理执行数据文件路径（CSV 或 Excel）
        config: 配置字典，包含 nursing_field_mapping 等

    Returns:
        NursingRecord 列表
    """
    # 读取文件
    df = _read_file_to_dataframe(file_path)

    # 获取字段映射
    field_mapping = config.get("nursing_field_mapping", {})
    df = _map_fields(df, field_mapping)

    # 获取药品名称映射表
    drug_mapping_file = config.get("drug_name_mapping_file", "data/drug_name_mapping.csv")
    drug_mapping_df = None
    if os.path.exists(drug_mapping_file):
        try:
            drug_mapping_df = pd.read_csv(drug_mapping_file)
        except Exception:
            pass

    records = []

    for _, row in df.iterrows():
        # 提取字段
        patient_id = _safe_get_field(row, "patient_id", "")
        administration_time = standardize_time(_safe_get_field(row, "administration_time"))
        drug_name_raw = _safe_get_field(row, "drug_name", "")
        dosage = _safe_get_field(row, "dosage", 0)
        route = _safe_get_field(row, "route", "")
        nurse = _safe_get_field(row, "nurse", "")
        prescription_id_ref = _safe_get_field(row, "prescription_id_ref", "")
        department = _safe_get_field(row, "department")

        # 跳过无效记录
        if not patient_id or not administration_time:
            continue

        # 归一化药品名称
        drug_name = standardize_drug_name(drug_name_raw, drug_mapping_df)

        # 转换剂量为浮点数
        try:
            dosage = float(dosage)
        except (ValueError, TypeError):
            dosage = 0.0

        record = NursingRecord(
            patient_id=str(patient_id),
            administration_time=administration_time,
            drug_name=drug_name,
            dosage=dosage,
            route=str(route) if route else "",
            nurse=str(nurse) if nurse else "",
            prescription_id_ref=str(prescription_id_ref) if prescription_id_ref else "",
            department=str(department) if department else None
        )
        records.append(record)

    return records