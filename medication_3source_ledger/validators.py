"""
数据验证模块 - 验证三源数据文件的必需字段
"""

from typing import List, Dict, Any, Optional
import pandas as pd


# 处方文件必需字段
PRESCRIPTION_REQUIRED_FIELDS = [
    "patient_id",
    "prescription_time",
    "drug_name",
    "dosage",
    "frequency",
    "route",
    "doctor",
    "prescription_id"
]

# 发药文件必需字段
DISPENSING_REQUIRED_FIELDS = [
    "patient_id",
    "dispensing_time",
    "drug_name",
    "quantity",
    "pharmacist",
    "prescription_id_ref"
]

# 护理执行文件必需字段
NURSING_REQUIRED_FIELDS = [
    "patient_id",
    "administration_time",
    "drug_name",
    "dosage",
    "route",
    "nurse",
    "prescription_id_ref"
]


class ValidationError:
    """验证错误"""

    def __init__(self, file_type: str, field: str, message: str):
        self.file_type = file_type
        self.field = field
        self.message = message

    def __str__(self) -> str:
        return f"[{self.file_type}] 字段 '{self.field }': {self.message}"

    def to_dict(self) -> Dict[str, str]:
        return {
            "file_type": self.file_type,
            "field": self.field,
            "message": self.message
        }


def validate_prescription_file(df: pd.DataFrame) -> List[ValidationError]:
    """
    验证处方数据文件

    Args:
        df: 处方数据 DataFrame

    Returns:
        验证错误列表
    """
    errors = []

    # 检查是否为空
    if df is None or df.empty:
        errors.append(ValidationError(
            "处方文件",
            "N/A",
            "文件为空或未提供"
        ))
        return errors

    # 检查必需字段
    for field in PRESCRIPTION_REQUIRED_FIELDS:
        if field not in df.columns:
            errors.append(ValidationError(
                "处方文件",
                field,
                f"缺少必需字段 '{field}'"
            ))

    # 检查 patient_id 是否为空
    if "patient_id" in df.columns:
        null_patient_ids = df[df["patient_id"].isna()]
        if not null_patient_ids.empty:
            errors.append(ValidationError(
                "处方文件",
                "patient_id",
                f"存在 {len(null_patient_ids)} 条 patient_id 为空的记录"
            ))

    # 检查 drug_name 是否为空
    if "drug_name" in df.columns:
        null_drug_names = df[df["drug_name"].isna()]
        if not null_drug_names.empty:
            errors.append(ValidationError(
                "处方文件",
                "drug_name",
                f"存在 {len(null_drug_names)} 条 drug_name 为空的记录"
            ))

    # 检查 prescription_time 是否有效
    if "prescription_time" in df.columns:
        invalid_times = []
        for idx, val in df["prescription_time"].items():
            if pd.isna(val):
                continue
            try:
                pd.to_datetime(val)
            except Exception:
                invalid_times.append((idx, val))

        if invalid_times:
            errors.append(ValidationError(
                "处方文件",
                "prescription_time",
                f"存在 {len(invalid_times)} 条无效的时间格式记录"
            ))

    return errors


def validate_dispensing_file(df: pd.DataFrame) -> List[ValidationError]:
    """
    验证发药数据文件

    Args:
        df: 发药数据 DataFrame

    Returns:
        验证错误列表
    """
    errors = []

    # 检查是否为空
    if df is None or df.empty:
        errors.append(ValidationError(
            "发药文件",
            "N/A",
            "文件为空或未提供"
        ))
        return errors

    # 检查必需字段
    for field in DISPENSING_REQUIRED_FIELDS:
        if field not in df.columns:
            errors.append(ValidationError(
                "发药文件",
                field,
                f"缺少必需字段 '{field}'"
            ))

    # 检查 patient_id 是否为空
    if "patient_id" in df.columns:
        null_patient_ids = df[df["patient_id"].isna()]
        if not null_patient_ids.empty:
            errors.append(ValidationError(
                "发药文件",
                "patient_id",
                f"存在 {len(null_patient_ids)} 条 patient_id 为空的记录"
            ))

    # 检查 drug_name 是否为空
    if "drug_name" in df.columns:
        null_drug_names = df[df["drug_name"].isna()]
        if not null_drug_names.empty:
            errors.append(ValidationError(
                "发药文件",
                "drug_name",
                f"存在 {len(null_drug_names)} 条 drug_name 为空的记录"
            ))

    # 检查 quantity 是否为有效数字
    if "quantity" in df.columns:
        invalid_quantities = []
        for idx, val in df["quantity"].items():
            if pd.isna(val):
                continue
            try:
                float(val)
            except (ValueError, TypeError):
                invalid_quantities.append((idx, val))

        if invalid_quantities:
            errors.append(ValidationError(
                "发药文件",
                "quantity",
                f"存在 {len(invalid_quantities)} 条无效的 quantity 格式记录"
            ))

    # 检查 dispensing_time 是否有效
    if "dispensing_time" in df.columns:
        invalid_times = []
        for idx, val in df["dispensing_time"].items():
            if pd.isna(val):
                continue
            try:
                pd.to_datetime(val)
            except Exception:
                invalid_times.append((idx, val))

        if invalid_times:
            errors.append(ValidationError(
                "发药文件",
                "dispensing_time",
                f"存在 {len(invalid_times)} 条无效的时间格式记录"
            ))

    return errors


def validate_nursing_file(df: pd.DataFrame) -> List[ValidationError]:
    """
    验证护理执行数据文件

    Args:
        df: 护理执行数据 DataFrame

    Returns:
        验证错误列表
    """
    errors = []

    # 检查是否为空
    if df is None or df.empty:
        errors.append(ValidationError(
            "护理执行文件",
            "N/A",
            "文件为空或未提供"
        ))
        return errors

    # 检查必需字段
    for field in NURSING_REQUIRED_FIELDS:
        if field not in df.columns:
            errors.append(ValidationError(
                "护理执行文件",
                field,
                f"缺少必需字段 '{field}'"
            ))

    # 检查 patient_id 是否为空
    if "patient_id" in df.columns:
        null_patient_ids = df[df["patient_id"].isna()]
        if not null_patient_ids.empty:
            errors.append(ValidationError(
                "护理执行文件",
                "patient_id",
                f"存在 {len(null_patient_ids)} 条 patient_id 为空的记录"
            ))

    # 检查 drug_name 是否为空
    if "drug_name" in df.columns:
        null_drug_names = df[df["drug_name"].isna()]
        if not null_drug_names.empty:
            errors.append(ValidationError(
                "护理执行文件",
                "drug_name",
                f"存在 {len(null_drug_names)} 条 drug_name 为空的记录"
            ))

    # 检查 dosage 是否为有效数字
    if "dosage" in df.columns:
        invalid_dosages = []
        for idx, val in df["dosage"].items():
            if pd.isna(val):
                continue
            try:
                float(val)
            except (ValueError, TypeError):
                invalid_dosages.append((idx, val))

        if invalid_dosages:
            errors.append(ValidationError(
                "护理执行文件",
                "dosage",
                f"存在 {len(invalid_dosages)} 条无效的 dosage 格式记录"
            ))

    # 检查 administration_time 是否有效
    if "administration_time" in df.columns:
        invalid_times = []
        for idx, val in df["administration_time"].items():
            if pd.isna(val):
                continue
            try:
                pd.to_datetime(val)
            except Exception:
                invalid_times.append((idx, val))

        if invalid_times:
            errors.append(ValidationError(
                "护理执行文件",
                "administration_time",
                f"存在 {len(invalid_times)} 条无效的时间格式记录"
            ))

    return errors


def validate_all(
    prescription_df: Optional[pd.DataFrame],
    dispensing_df: Optional[pd.DataFrame],
    nursing_df: Optional[pd.DataFrame]
) -> Dict[str, Any]:
    """
    汇总验证所有三源数据文件

    Args:
        prescription_df: 处方数据 DataFrame
        dispensing_df: 发药数据 DataFrame
        nursing_df: 护理执行数据 DataFrame

    Returns:
        验证结果字典，包含:
        - is_valid: bool, 是否全部通过验证
        - errors: List[ValidationError], 所有错误列表
        - error_count: int, 错误总数
        - prescription_errors: List[ValidationError], 处方文件错误
        - dispensing_errors: List[ValidationError], 发药文件错误
        - nursing_errors: List[ValidationError], 护理执行文件错误
    """
    prescription_errors = validate_prescription_file(prescription_df)
    dispensing_errors = validate_dispensing_file(dispensing_df)
    nursing_errors = validate_nursing_file(nursing_df)

    all_errors = prescription_errors + dispensing_errors + nursing_errors

    return {
        "is_valid": len(all_errors) == 0,
        "errors": all_errors,
        "error_count": len(all_errors),
        "prescription_errors": prescription_errors,
        "dispensing_errors": dispensing_errors,
        "nursing_errors": nursing_errors
    }


def format_validation_report(validation_result: Dict[str, Any]) -> str:
    """
    格式化验证报告为可读字符串

    Args:
        validation_result: validate_all() 返回的结果

    Returns:
        格式化的报告字符串
    """
    if validation_result["is_valid"]:
        return "✓ 所有数据文件验证通过"

    lines = []
    lines.append(f"✗ 验证失败，共 {validation_result['error_count']} 个错误:")
    lines.append("")

    if validation_result["prescription_errors"]:
        lines.append("【处方文件】")
        for err in validation_result["prescription_errors"]:
            lines.append(f"  - {str(err)}")
        lines.append("")

    if validation_result["dispensing_errors"]:
        lines.append("【发药文件】")
        for err in validation_result["dispensing_errors"]:
            lines.append(f"  - {str(err)}")
        lines.append("")

    if validation_result["nursing_errors"]:
        lines.append("【护理执行文件】")
        for err in validation_result["nursing_errors"]:
            lines.append(f"  - {str(err)}")
        lines.append("")

    return "\n".join(lines)
