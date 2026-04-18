"""
配置加载模块 - 出院带药三源一致性Ledger
统一管理配置文件加载、CLI参数合并和字段映射获取
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional

import yaml


# 默认配置
DEFAULT_CONFIG = {
    "time_window_minutes": 30,
    "drug_name_mapping_file": "data/drug_name_mapping.csv",
    "his_field_mapping": {
        "patient_id": "patient_id",
        "prescription_time": "prescription_time",
        "drug_name": "drug_name",
        "dosage": "dosage",
        "frequency": "frequency",
        "route": "route",
        "doctor": "doctor",
        "prescription_id": "prescription_id",
        "department": "department",
    },
    "pharmacy_field_mapping": {
        "patient_id": "patient_id",
        "dispensing_time": "dispensing_time",
        "drug_name": "drug_name",
        "quantity": "quantity",
        "pharmacist": "pharmacist",
        "prescription_id_ref": "prescription_id_ref",
    },
    "nursing_field_mapping": {
        "patient_id": "patient_id",
        "administration_time": "administration_time",
        "drug_name": "drug_name",
        "dosage": "dosage",
        "route": "route",
        "nurse": "nurse",
        "prescription_id_ref": "prescription_id_ref",
    },
    "output": {
        "table_style": "grid",
        "bootstrap_version": 5,
        "chart_theme": "light",
    },
    "detection": {
        "quantity_tolerance": 2,
        "quantity_tolerance_percent": 0.1,
        "time_window_exceed_ratio": 1.5,
        "frequency_mapping": {
            "qd": 24,
            "bid": 12,
            "tid": 8,
            "qid": 6,
            "q8h": 8,
            "q6h": 6,
            "q12h": 12,
            "qn": 24,
            "prn": 24,
        },
    },
}


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """
    加载配置文件

    Args:
        config_path: 配置文件路径，默认为 config.yaml（位于项目根目录）

    Returns:
        配置字典
    """
    if config_path is None:
        # 尝试从项目根目录查找 config.yaml
        # 对于包内调用，项目根目录是模块目录的父目录
        config_path = Path(__file__).parent.parent / "config.yaml"
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        # 返回默认配置
        return DEFAULT_CONFIG.copy()

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        # 合并默认配置，确保所有必需字段都存在
        merged = DEFAULT_CONFIG.copy()
        if config:
            # 深度合并配置
            for key, value in config.items():
                if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                    merged[key].update(value)
                else:
                    merged[key] = value

        return merged
    except Exception as e:
        # 配置文件解析失败时返回默认配置
        print(f"警告: 配置文件加载失败 ({e})，使用默认配置")
        return DEFAULT_CONFIG.copy()


def merge_cli_args(config: Dict[str, Any], cli_args: Dict[str, Any]) -> Dict[str, Any]:
    """
    合并命令行参数到配置中

    CLI参数会覆盖配置文件中的对应值

    Args:
        config: 从配置文件加载的配置字典
        cli_args: 命令行参数字典，只包含需要覆盖的参数

    Returns:
        合并后的配置字典
    """
    merged = config.copy()

    # 时间窗口
    if "time_window" in cli_args and cli_args["time_window"] is not None:
        merged["time_window_minutes"] = cli_args["time_window"]

    # 输出格式
    if "output" in cli_args and cli_args["output"] is not None:
        merged["output"] = merged.get("output", {}).copy()
        merged["output"]["cli_output"] = cli_args["output"]

    # 配置文件路径（不合并，仅记录）
    if "config_path" in cli_args:
        merged["_config_path"] = cli_args["config_path"]

    # pickle文件路径
    if "pickle" in cli_args:
        merged["_pickle_path"] = cli_args["pickle"]

    return merged


def get_field_mapping(config: Dict[str, Any], system: str) -> Dict[str, str]:
    """
    获取指定系统的字段映射

    Args:
        config: 配置字典
        system: 系统名称，取值为 "his"、"pharmacy" 或 "nursing"

    Returns:
        字段映射字典，key为标准字段名，value为原始字段名

    Raises:
        ValueError: 当 system 不在支持范围内时
    """
    valid_systems = ["his", "pharmacy", "nursing"]
    if system not in valid_systems:
        raise ValueError(f"不支持的系统: {system}，支持的系统: {valid_systems}")

    mapping_key = f"{system}_field_mapping"
    mapping = config.get(mapping_key, {})

    if not mapping:
        # 返回空字典而不是抛出异常，便于调试
        return {}

    return mapping


def get_frequency_mapping(config: Dict[str, Any]) -> Dict[str, int]:
    """
    获取频率到小时数的映射

    Args:
        config: 配置字典

    Returns:
        频率映射字典，如 {"q8h": 8, "qid": 6, ...}
    """
    detection_config = config.get("detection", {})
    frequency_mapping = detection_config.get("frequency_mapping", {})

    # 确保默认频率映射存在
    default_frequencies = {
        "qd": 24,
        "bid": 12,
        "tid": 8,
        "qid": 6,
        "q8h": 8,
        "q6h": 6,
        "q12h": 12,
        "qn": 24,
        "prn": 24,
    }

    result = default_frequencies.copy()
    result.update(frequency_mapping)
    return result


def get_detection_thresholds(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    获取断裂检测阈值配置

    Args:
        config: 配置字典

    Returns:
        检测阈值字典
    """
    detection_config = config.get("detection", {})

    return {
        "quantity_tolerance": detection_config.get("quantity_tolerance", 2),
        "quantity_tolerance_percent": detection_config.get("quantity_tolerance_percent", 0.1),
        "time_window_exceed_ratio": detection_config.get("time_window_exceed_ratio", 1.5),
    }


def get_drug_name_mapping_path(config: Dict[str, Any]) -> str:
    """
    获取药品通用名映射表文件路径

    Args:
        config: 配置字典

    Returns:
        映射表文件路径（相对于项目根目录）
    """
    return config.get("drug_name_mapping_file", "data/drug_name_mapping.csv")


def get_project_root() -> Path:
    """
    获取项目根目录

    Returns:
        项目根目录的 Path 对象
    """
    return Path(__file__).parent.parent
