"""
数据模型定义 - 出院带药三源一致性Ledger
定义处方、发药、护理执行记录的数据结构，以及断裂类型枚举
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Any


class MedicationBreakType(Enum):
    """断裂类型枚举"""
    PRESCRIBED_NOT_DISPENSED = "开了方未发药"           # 处方开了但药房未发药
    DISPENSED_NOT_ADMINISTERED = "发了药未执行"          # 药房发了药但护理未执行
    QUANTITY_MISMATCH = "数量不匹配"                     # 发药数量与执行数量不匹配
    TIME_WINDOW_EXCEEDED = "时间窗口超限"                # 执行时间超过处方要求时间窗口
    SPEC_MISMATCH = "规格不匹配"                        # 处方规格与发药规格不一致


@dataclass
class PrescriptionRecord:
    """处方记录 dataclass"""
    patient_id: str                      # 患者ID
    prescription_time: datetime          # 开方时间
    drug_name: str                        # 药品名称
    dosage: str                           # 单次剂量（如 "0.5g"）
    frequency: str                       # 用药频率（如 "q8h", "bid", "tid"）
    route: str                            # 给药途径（如 "口服", "静脉注射"）
    doctor: str                           # 开方医生
    prescription_id: str                  # 处方ID
    department: Optional[str] = None      # 科室（可选）
    unit: Optional[str] = None            # 剂量单位（可选，如 "g", "mg", "ml"）


@dataclass
class DispensingRecord:
    """发药记录 dataclass"""
    patient_id: str                      # 患者ID
    dispensing_time: datetime            # 发药时间
    drug_name: str                        # 药品名称
    quantity: float                      # 发药数量
    pharmacist: str                       # 药师
    prescription_id_ref: str              # 关联处方ID
    department: Optional[str] = None     # 科室（可选）
    unit: Optional[str] = None           # 单位（可选）


@dataclass
class NursingRecord:
    """护理执行记录 dataclass"""
    patient_id: str                      # 患者ID
    administration_time: datetime         # 执行时间
    drug_name: str                        # 药品名称
    dosage: float                        # 执行剂量
    route: str                            # 给药途径
    nurse: str                            # 执行护士
    prescription_id_ref: str              # 关联处方ID
    department: Optional[str] = None      # 科室（可选）


@dataclass
class BreakRecord:
    """断裂记录 dataclass - 记录所有断点信息"""
    break_type: MedicationBreakType      # 断裂类型
    patient_id: str                       # 患者ID
    drug_name: str                        # 药品名称
    prescription_record: Optional[PrescriptionRecord] = None  # 关联处方记录
    dispensing_record: Optional[DispensingRecord] = None      # 关联发药记录
    nursing_record: Optional[NursingRecord] = None             # 关联执行记录
    description: str = ""                 # 断裂描述
    suggested_action: str = ""            # 建议操作
    department: Optional[str] = None     # 科室
    detected_at: datetime = field(default_factory=datetime.now)  # 检测时间

    def to_dict(self) -> dict:
        """转换为字典格式，便于序列化和输出"""
        return {
            "break_type": self.break_type.value,
            "patient_id": self.patient_id,
            "drug_name": self.drug_name,
            "prescription_time": self.prescription_record.prescription_time.isoformat() if self.prescription_record else None,
            "dispensing_time": self.dispensing_record.dispensing_time.isoformat() if self.dispensing_record else None,
            "administration_time": self.nursing_record.administration_time.isoformat() if self.nursing_record else None,
            "description": self.description,
            "suggested_action": self.suggested_action,
            "department": self.department,
            "detected_at": self.detected_at.isoformat()
        }